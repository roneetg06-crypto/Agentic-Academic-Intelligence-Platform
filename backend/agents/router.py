import logging
import re
from typing import Any, Literal

from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, StateGraph
from pydantic import BaseModel
from sqlalchemy.orm import Session

from agents.academic_agent import AcademicAgent
from agents.early_warning_agent import EarlyWarningAgent
from agents.llm_client import GroqClient
from agents.mcp_client import McpToolClient
from agents.policy_agent import PolicyAgent
from agents.prompts.router_prompt import ROUTER_SYSTEM_PROMPT
from agents.state import RouterState
from agents.tools.academic_tools import ToolPermissionError, resolve_student
from api.core.config import get_settings
from api.models.user import User


class RouterDecision(BaseModel):
    agent: Literal["policy", "academic", "early_warning", "out_of_scope"]
    mode: Literal["single", "scan"] | None = None
    roll_number: str | None = None


logger = logging.getLogger(__name__)

_POLICY_KEYWORDS = (
    "minimum",
    "requirement",
    "eligible",
    "eligibility",
    "rule",
    "policy",
    "detain",
    "detention",
    "condonation",
    "syllabus",
    "credits",
    "grading",
    "handbook",
    "regulation",
)

_SUBJECT_INDICATORS = (
    "cs301",
    "cs302",
    "cs303",
    "cs304",
    "cs305",
    "cs306",
    "dbms",
    "operating system",
    "computer network",
    "machine learning",
    "software engineering",
)


def _safe_llm_error_message(exc: Exception) -> str:
    msg = str(exc).lower()
    if "429" in msg or "rate" in msg:
        return "The AI service is currently rate limited. Please try again shortly."
    if "timeout" in msg or "timed out" in msg:
        return "The AI service timed out. Please try again."
    if "404" in msg or "model" in msg:
        return "The configured AI model is unavailable."
    return "The AI service is temporarily unreachable."


def _keyword_fallback(question: str) -> RouterDecision:
    q = question.lower()
    has_roll = bool(re.search(r"\b\d{2}[a-z]{2,5}\d{3}\b", q))
    has_personal = bool(re.search(r"\b(my|mera|meri|mere)\b", q))
    has_subject = any(s in q for s in _SUBJECT_INDICATORS)
    has_student_or_subject = has_roll or has_personal or has_subject

    if any(k in q for k in _POLICY_KEYWORDS) and not has_student_or_subject:
        return RouterDecision(agent="policy")
    if any(k in q for k in ("attendance", "marks", "percent")):
        return RouterDecision(agent="academic")
    if any(k in q for k in ("at risk", "at-risk", "intervention", "recovery plan")):
        match = re.search(r"\b\d{2}[A-Z]{2,5}\d{3}\b", question, re.IGNORECASE)
        if match:
            return RouterDecision(
                agent="early_warning",
                mode="single",
                roll_number=match.group(0).upper(),
            )
        return RouterDecision(agent="early_warning", mode="scan")
    return RouterDecision(agent="out_of_scope")


def classify_node(state: RouterState, config: RunnableConfig) -> dict[str, Any]:
    cfg = config.get("configurable", {})
    llm: GroqClient | None = cfg.get("llm_client")
    try:
        client = llm or GroqClient()
        decision = client.structured_chat(
            messages=[
                {"role": "system", "content": ROUTER_SYSTEM_PROMPT},
                {"role": "user", "content": state["question"]},
            ],
            response_model=RouterDecision,
            temperature=0.0,
        )
    except Exception:
        decision = _keyword_fallback(state["question"])

    return {
        "decision": decision.model_dump(),
        "trace": [*state["trace"], "classify"],
    }


def _route_after_classify(state: RouterState) -> str:
    decision = state.get("decision") or {}
    agent = decision.get("agent", "out_of_scope")
    # Deterministic role gate AFTER classification
    if agent == "early_warning" and state["role"] == "STUDENT":
        return "reject"
    if agent in ("policy", "academic", "early_warning", "out_of_scope"):
        return agent
    return "out_of_scope"


def policy_node(state: RouterState, config: RunnableConfig) -> dict[str, Any]:
    cfg = config.get("configurable", {})
    db: Session = cfg["db"]
    llm: GroqClient | None = cfg.get("llm_client")
    access_token: str | None = cfg.get("access_token")
    use_mcp = bool(get_settings().USE_MCP and access_token)
    trace = [*state["trace"], "policy", "via_mcp" if use_mcp else "via_direct"]
    try:
        if use_mcp:
            mcp_res = McpToolClient().call(
                "retrieve_policy_documents",
                access_token,
                query=state["question"],
            )
            results = mcp_res.get("results", [])
            if not results:
                return {
                    "agent_used": "policy",
                    "answer": "Not found in official policy.",
                    "citations": [],
                    "trace": trace,
                }
        agent = PolicyAgent(llm_client=llm)
        res = agent.answer(db, state["question"])
        return {
            "agent_used": "policy",
            "answer": res.answer,
            "citations": [c.model_dump() for c in res.citations],
            "trace": trace,
        }
    except Exception as exc:
        logger.exception("PolicyAgent failed")
        return {
            "agent_used": "policy",
            "answer": _safe_llm_error_message(exc),
            "error": "policy_agent_error",
            "trace": trace,
        }


def academic_node(state: RouterState, config: RunnableConfig) -> dict[str, Any]:
    cfg = config.get("configurable", {})
    db: Session = cfg["db"]
    user: User = cfg["user"]
    llm: GroqClient | None = cfg.get("llm_client")
    access_token: str | None = cfg.get("access_token")
    use_mcp = bool(get_settings().USE_MCP and access_token)
    trace = [*state["trace"], "academic", "via_mcp" if use_mcp else "via_direct"]
    try:
        if use_mcp:
            mcp_data = McpToolClient().call("get_student_attendance", access_token)
            if "marks" in state["question"].lower():
                mcp_data = McpToolClient().call("get_student_marks", access_token)
            agent = AcademicAgent(llm_client=llm)
            res = agent.answer(db, user, state["question"])
            return {
                "agent_used": "academic",
                "answer": res.answer,
                "data": res.data or mcp_data,
                "trace": trace,
            }
        agent = AcademicAgent(llm_client=llm)
        res = agent.answer(db, user, state["question"])
        return {
            "agent_used": "academic",
            "answer": res.answer,
            "data": res.data,
            "trace": trace,
        }
    except Exception as exc:
        logger.exception("AcademicAgent failed")
        return {
            "agent_used": "academic",
            "answer": _safe_llm_error_message(exc),
            "error": "academic_agent_error",
            "trace": trace,
        }


def early_warning_node(state: RouterState, config: RunnableConfig) -> dict[str, Any]:
    cfg = config.get("configurable", {})
    db: Session = cfg["db"]
    user: User = cfg["user"]
    llm: GroqClient | None = cfg.get("llm_client")
    decision = state.get("decision") or {}
    trace = [*state["trace"], "early_warning"]
    try:
        agent = EarlyWarningAgent(llm_client=llm)
        if decision.get("mode") == "single" and decision.get("roll_number"):
            resolved = resolve_student(db, user, decision["roll_number"])
            res = agent.draft_for_student(db, user, resolved["student_id"])
            return {
                "agent_used": "early_warning",
                "answer": (
                    res.get("status")
                    or f"Drafted intervention plan for {decision['roll_number']}."
                ),
                "data": res.get("plan"),
                "intervention_id": res.get("intervention_id"),
                "trace": trace,
            }
        summaries = agent.scan_and_draft(db, user)
        return {
            "agent_used": "early_warning",
            "answer": f"Scanned and drafted {len(summaries)} intervention plan(s).",
            "data": {"summaries": summaries},
            "trace": trace,
        }
    except ToolPermissionError:
        return {
            "agent_used": "early_warning",
            "answer": "You are not allowed to use this feature.",
            "error": "permission_denied",
            "trace": trace,
        }
    except Exception as exc:
        logger.exception("EarlyWarningAgent failed")
        return {
            "agent_used": "early_warning",
            "answer": _safe_llm_error_message(exc),
            "error": "early_warning_agent_error",
            "trace": trace,
        }


def reject_node(state: RouterState) -> dict[str, Any]:
    return {
        "agent_used": "reject",
        "answer": "You are not allowed to use this feature.",
        "trace": [*state["trace"], "reject"],
    }


def out_of_scope_node(state: RouterState) -> dict[str, Any]:
    return {
        "agent_used": "out_of_scope",
        "answer": "I can help with college rules, attendance, marks, and student support plans.",
        "trace": [*state["trace"], "out_of_scope"],
    }


def build_graph():
    graph = StateGraph(RouterState)
    graph.add_node("classify", classify_node)
    graph.add_node("policy", policy_node)
    graph.add_node("academic", academic_node)
    graph.add_node("early_warning", early_warning_node)
    graph.add_node("reject", reject_node)
    graph.add_node("out_of_scope", out_of_scope_node)

    graph.set_entry_point("classify")
    graph.add_conditional_edges(
        "classify",
        _route_after_classify,
        {
            "policy": "policy",
            "academic": "academic",
            "early_warning": "early_warning",
            "reject": "reject",
            "out_of_scope": "out_of_scope",
        },
    )

    for node in ("policy", "academic", "early_warning", "reject", "out_of_scope"):
        graph.add_edge(node, END)

    return graph.compile()


_compiled_graph = build_graph()


def run_router(
    db: Session,
    user: User,
    question: str,
    llm_client: GroqClient | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    initial_state: RouterState = {
        "question": question,
        "user_id": str(user.id),
        "role": user.role.value,
        "decision": None,
        "agent_used": None,
        "answer": None,
        "citations": None,
        "data": None,
        "intervention_id": None,
        "error": None,
        "trace": [],
    }
    return _compiled_graph.invoke(
        initial_state,
        config={
            "configurable": {
                "db": db,
                "user": user,
                "llm_client": llm_client,
                "access_token": access_token,
            }
        },
    )
