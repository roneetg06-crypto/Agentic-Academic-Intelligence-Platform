# Agentic Academic Intelligence Platform: Multi-Agent Student Risk Detection, Policy RAG, and Secure Records Query System

**Product Name:** RRR AI  
**Tagline:** *Know the Rules. Track the Records. Lead the Recovery.*

The **Agentic Academic Intelligence Platform: Multi-Agent Student Risk Detection, Policy RAG, and Secure Records Query System** (`RRR AI`) is a full-stack academic management and AI decision-support platform. It combines deterministic SQL rules, role-based access control (**RBAC** — permissions based on whether a user is a Student, Faculty, or Head of Department), and three specialized AI agents orchestrated by **LangGraph** (a framework for building stateful multi-step AI workflows).

---

## 2. Problem Statement
1. **Late detection of struggling students:** Attendance shortages and low internal marks are often noticed only at the end of the semester, when it is too late to recover.
2. **Time lost searching rules:** Students and faculty spend hours searching long PDF academic handbooks for attendance, condonation, detention, and grading rules.
3. **Slow access to attendance and marks:** Checking per-subject percentages, class-wide at-risk lists, and historical records requires navigating multiple spreadsheets or portals.

---

## 3. What the System Does

| Role | Capabilities |
| --- | --- |
| **Student** | View own attendance and internal marks, see approved recovery plans, ask policy/attendance/marks questions in chat. |
| **Faculty** | View own subjects and class lists, scan for at-risk students, draft/edit/approve/reject intervention plans for own students. |
| **HOD** | View department-wide overview, upload policy PDFs, inspect audit logs, review all interventions, query any subject or student. |

---

## 4. Architecture Overview

```mermaid
flowchart LR
    UI["Web UI (Student / Faculty / HOD)"] --> FE["React Frontend (Vercel)"]
    FE -->|HTTPS + JWT| API["FastAPI Backend (Render)<br/>Auth, RBAC, Rate Limit, Audit"]
    API --> RE["Deterministic Rules Engine<br/>(Python + SQL)"]
    API --> LG["LangGraph Router"]
    LG --> A1["Early-Warning Agent"]
    LG --> A2["Policy RAG Agent"]
    LG --> A3["Academic Query Agent"]
    A1 --> TOOLS["Agent Tools<br/>(Direct or FastMCP)"]
    A2 --> TOOLS
    A3 --> TOOLS
    TOOLS --> DB[("Supabase PostgreSQL<br/>+ pgvector")]
    A1 -.->|Structured JSON| GROQ["Groq LLM API"]
    A2 -.->|Grounded Answer| GROQ
    A3 -.->|Intent + Formatting| GROQ
    LG -.->|Classify| GROQ
```
*System architecture showing deterministic Python/SQL components and external Groq LLM calls.*

**Plain-English Walkthrough of One Request:**
1. A user types a question in the React chat panel and clicks Send.
2. The browser sends `POST /api/v1/chat` with a **JWT** (JSON Web Token — a signed digital pass proving who the user is).
3. FastAPI verifies the token, checks the rate limit (20 requests/minute), and passes the question to the LangGraph Router.
4. The Router classifies the intent, runs a deterministic Python role gate, and calls the matching agent.
5. The agent fetches real numbers or policy chunks from PostgreSQL, asks Groq to format a clear answer, logs the event to `audit_logs`, and returns the response.

See [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) for all 7 diagrams.

---

## 5. How the Agents Work

> **Important:** All numbers (attendance percentages, marks averages, thresholds, and risk flags) are calculated by deterministic Python and SQL in `api/services/rules_engine.py`, never by the LLM.

### LangGraph Router / Supervisor (`backend/agents/router.py`)
- **Purpose:** Routes each question to the right agent and enforces role permissions.
- **Flow:** `classify_node` (Groq `structured_chat` with keyword fallback) → deterministic role gate (`STUDENT` cannot use `early_warning`) → target agent node → `END`.

### Agent 1: Early-Warning and Intervention Agent (`backend/agents/early_warning_agent.py`)
- **Purpose:** Evaluates at-risk students and drafts structured recovery plans (`InterventionPlan`).
- **Tools:** `evaluate_support_flags`, `create_draft_intervention`, `find_students_needing_intervention` (`agents/tools/intervention_tools.py`).
- **Safety:** Always saves drafts as `PENDING_APPROVAL` and skips the LLM if no flags exist.

### Agent 2: Policy and Syllabus RAG Agent (`backend/agents/policy_agent.py`)
- **Purpose:** Answers college rule questions strictly from uploaded policy PDFs.
- **Tools:** `retrieve_policy_documents`, `format_context`, `format_citations` (`agents/tools/policy_tools.py`).
- **Safety:** If no relevant chunks are found, returns `"Not found in official policy."` without calling the LLM; drops any invalid citations.

### Agent 3: Live Academic Query Agent (`backend/agents/academic_agent.py`)
- **Purpose:** Answers live attendance and internal marks questions.
- **Tools:** `get_student_attendance`, `get_student_marks`, `get_class_below_threshold`, `resolve_student` (`agents/tools/academic_tools.py`).
- **Safety:** Forces `STUDENT` queries to their own record; checks `assert_student_access` / `assert_subject_access` for `FACULTY` and `HOD`.

---

## 6. Human-in-the-Loop Approval
Every AI-generated intervention starts in `PENDING_APPROVAL`. Faculty or HOD can edit (`PATCH /api/v1/interventions/{id}`), approve (`POST .../approve`), or reject with a reason (`POST .../reject`). Students can only see `APPROVED` plans via `GET /api/v1/students/me/interventions`.

---

## 7. RAG Pipeline Explained
**RAG** (Retrieval-Augmented Generation — searching your own documents before asking the AI to answer) works in two stages:
1. **Ingestion:** `extract_pages` (`pypdf`) → `chunk_page` (800 chars, 150 overlap) → **embeddings** (lists of 384 numbers representing meaning, created by `all-MiniLM-L6-v2`) → stored in `policy_chunks` using **pgvector** (a PostgreSQL extension for vector similarity search).
2. **Query:** Embed question → HNSW cosine similarity search → Groq LLM (`temperature=0.0`) → verified `[Document, p.X]` citations or `"Not found in official policy."`.

---

## 8. Security Design
- **Authentication:** `passlib` bcrypt password hashing (`bcrypt==4.0.1`) + HS256 JWT access (60 min) and refresh (7 days) tokens.
- **RBAC & Ownership:** `require_roles()`, `assert_student_access()`, and `assert_subject_access()` in `api/core/rbac.py`.
- **Audit Logging:** `log_action()` in `api/services/audit.py` records logins, denials, and chat metadata while auto-redacting `password`, `token`, `api_key`, and `authorization`.
- **Rate Limiting & Hardening:** 20 req/min on `/chat`, 45s timeout, security headers middleware, and `/docs` disabled in production.

---

## 9. Technology Stack

| Layer | Technology | Why We Used It |
| --- | --- | --- |
| Backend API | FastAPI + Uvicorn | Fast async Python API with automatic OpenAPI schema. |
| Orchestration | LangGraph + LangChain Core | Stateful multi-agent routing with deterministic guards. |
| LLM Provider | Groq (`groq` SDK) | Low-latency inference with JSON schema mode. |
| Embeddings | `sentence-transformers` (`all-MiniLM-L6-v2`) | Self-hosted 384-dim embeddings with zero per-call cost. |
| Database | Supabase PostgreSQL + `pgvector` | Relational academic data + vector search in one DB. |
| ORM & Migrations | SQLAlchemy 2 + Alembic | Type-safe queries and versioned schema migrations. |
| Frontend | React 19 + Vite + Tailwind CSS | Responsive institutional UI with self-hosted Poppins font. |
| Tool Protocol | FastMCP (`fastmcp`) | Optional in-process or standalone **MCP** (Model Context Protocol) tool server. |
| Testing | `pytest` + `pytest-cov` + `httpx` | Unit, integration, and security regression testing. |
| Deployment | Docker + Render + Vercel | Containerized backend and static edge frontend. |

---

## 10. Database Design

```mermaid
erDiagram
    users ||--o| students : "has profile"
    users ||--o{ subjects : "teaches"
    users ||--o{ interventions : "creates/reviews"
    users ||--o{ audit_logs : "performs"
    students ||--o{ attendance_records : "has"
    students ||--o{ internal_marks : "has"
    students ||--o{ interventions : "receives"
    subjects ||--o{ attendance_records : "tracks"
    subjects ||--o{ internal_marks : "evaluates"
    subjects ||--o{ interventions : "relates to"
```
*Entity-Relationship diagram of the 8 PostgreSQL tables.*

Tables: `users`, `students`, `subjects`, `attendance_records`, `internal_marks`, `interventions`, `policy_chunks`, `audit_logs`.

---

## 11. Project Structure
```text
rrr-ai/
├── backend/              # FastAPI, LangGraph agents, MCP server, Alembic, tests
│   ├── api/              # Core config, DB, RBAC, models, schemas, routers, services
│   ├── agents/           # LangGraph router, 3 agents, prompts, tools, Groq client
│   ├── mcp_server/       # FastMCP server wrapping 3 read-only tools
│   ├── alembic/          # Database migrations
│   ├── scripts/          # Seed, PDF ingest, DB/LLM checks, OpenAPI export
│   └── tests/            # Pytest unit and live integration tests
├── frontend/             # React + Vite + Tailwind CSS web application
│   └── src/              # Pages, UI components, AuthContext, Axios client
└── docs/                 # Architecture diagrams, API docs, File Guide, Demo QA
```
See [docs/FILE_GUIDE.md](./docs/FILE_GUIDE.md) for every file in the repository.

---

## 12. Getting Started (Local)

### Backend (Windows PowerShell)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Fill in DATABASE_URL, GROQ_API_KEY, GROQ_MODEL, JWT_SECRET in .env
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\python.exe scripts/seed.py
.\.venv\Scripts\python.exe scripts/ingest_pdf.py ../docs/sample_policy.pdf "Academic Policy Handbook"
.\.venv\Scripts\uvicorn.exe api.main:app --reload --port 8000
```

### Frontend
```powershell
cd frontend
npm install --include=dev
npm run dev
```

### Demo Logins (Password: `Demo@1234`)
| Role | Email |
| --- | --- |
| HOD | `hod@rrr.edu` |
| Faculty | `faculty1@rrr.edu` .. `faculty5@rrr.edu` |
| Student | `student1@rrr.edu` .. `student100@rrr.edu` |

---

## 13. How to Use
See [docs/demo_questions.md](./docs/demo_questions.md) for role-by-role walkthrough questions and expected answers.

---

## 14. Testing
```powershell
cd backend
# Run all mocked unit & security tests with coverage (>=80%)
.\.venv\Scripts\pytest.exe -m "not live"

# Run live Groq + Supabase integration tests
.\.venv\Scripts\pytest.exe -m live --no-cov
```

---

## 15. Deployment
See [docs/deployment_env.md](./docs/deployment_env.md) for Render (backend Docker) and Vercel (frontend) environment variables and secret-rotation steps.

---

## 16. API Overview
See [docs/API.md](./docs/API.md) and [docs/openapi.json](./docs/openapi.json) for all 25 endpoints.

---

## 17. Evaluation, Limitations, and Future Work
- **Limitations:** In-memory rate limiting resets on server restart; `playwright` E2E tests are not yet added.
- **Future Work:** Placements module, multi-college tenancy, email/SMS notifications, and MCP-first tool execution.

---

## 18. Troubleshooting
- **Groq 404 / LLM down:** Ensure `GROQ_BASE_URL=https://api.groq.com` (no `/openai/v1` for the `groq` SDK) and `GROQ_MODEL=openai/gpt-oss-120b`, then restart `uvicorn`.
- **CORS / Network Error:** Ensure `FRONTEND_URL` matches your frontend origin exactly (no trailing slash) and `VITE_API_URL` ends with `/api/v1`.
- **pgvector missing:** Run `backend/scripts/enable_pgvector.sql` in the Supabase SQL Editor.

---

## 19. Project Team, Course, License, and Acknowledgements
- **Author / Team:** `[Your Name / Team]`
- **Course / Institution:** `[Course Name / Institution]`
- **License:** `[MIT / Academic License]`
- **Acknowledgements:** FastAPI, LangGraph, Groq, Supabase, `pgvector`, `sentence-transformers`, React, and Tailwind CSS.
