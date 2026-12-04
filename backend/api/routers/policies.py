import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from agents.policy_agent import PolicyAgent, PolicyAnswer
from api.core.database import get_db
from api.core.deps import get_current_user
from api.core.rbac import require_hod
from api.models.policy_chunk import PolicyChunk
from api.models.user import User
from api.services.audit import get_client_ip, log_action
from api.services.ingestion import ingest_pdf

router = APIRouter(prefix="/policies", tags=["policies"])

MAX_PDF_BYTES = 20 * 1024 * 1024  # 20 MB


class PolicyUploadOut(BaseModel):
    document_name: str
    pages: int
    chunks: int


class PolicyDocumentOut(BaseModel):
    document_name: str
    chunk_count: int


class PolicyAskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)


@router.post("/upload", response_model=PolicyUploadOut, status_code=status.HTTP_201_CREATED)
async def upload_policy_pdf(
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(require_hod),
    db: Session = Depends(get_db),
) -> PolicyUploadOut:
    """Upload and ingest a policy PDF (HOD only, max 20MB)."""
    if file.content_type not in ("application/pdf", "application/x-pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are allowed",
        )

    content = await file.read()
    if len(content) > MAX_PDF_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="PDF exceeds maximum size of 20MB",
        )

    document_name = Path(file.filename or "policy.pdf").name
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(content)
        tmp_path = Path(tmp.name)

    try:
        result = ingest_pdf(db, tmp_path, document_name)
    finally:
        tmp_path.unlink(missing_ok=True)

    log_action(
        db=db,
        user_id=current_user.id,
        action="UPLOAD_POLICY_PDF",
        resource="policies/upload",
        details={"document_name": document_name, **result},
        ip_address=get_client_ip(request),
    )
    return PolicyUploadOut(document_name=document_name, **result)


@router.get("", response_model=list[PolicyDocumentOut])
def list_policies(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PolicyDocumentOut]:
    """List ingested policy documents and their chunk counts."""
    stmt = (
        select(
            PolicyChunk.document_name,
            func.count(PolicyChunk.id).label("chunk_count"),
        )
        .group_by(PolicyChunk.document_name)
        .order_by(PolicyChunk.document_name)
    )
    rows = db.execute(stmt).all()
    return [
        PolicyDocumentOut(document_name=r.document_name, chunk_count=int(r.chunk_count))
        for r in rows
    ]


@router.post("/ask", response_model=PolicyAnswer)
def ask_policy(
    payload: PolicyAskRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PolicyAnswer:
    """Ask a question answered strictly from ingested policy documents."""
    agent = PolicyAgent()
    result = agent.answer(db, payload.question)
    log_action(
        db=db,
        user_id=current_user.id,
        action="ASK_POLICY",
        resource="policies/ask",
        details={
            "question_length": len(payload.question),
            "grounded": result.grounded,
        },
        ip_address=get_client_ip(request),
    )
    return result
