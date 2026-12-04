from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.exceptions import AppError
from backend.app.core.permissions import current_user
from backend.app.database.models import CustodyEvent, Evidence, User
from backend.app.database.session import get_db
from backend.app.schemas.common import AnalysisRequest, EvidenceResponse, IntegrityResponse
from backend.app.services.evidence import record_integrity_result, register_upload, run_analysis
from backend.app.storage.local import storage

router = APIRouter(prefix="/evidence", tags=["evidence"])


@router.post("/upload", response_model=EvidenceResponse, status_code=201)
async def upload_evidence(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> Evidence:
    if not file.filename:
        raise AppError("A filename is required.", 422, "invalid_upload")
    return await register_upload(db, file, user.id)


@router.post("/analyze", response_model=EvidenceResponse)
def analyze_evidence(
    payload: AnalysisRequest,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> Evidence:
    evidence = db.scalar(select(Evidence).where(Evidence.evidence_id == payload.evidence_id))
    if not evidence:
        raise AppError("Evidence not found.", 404, "evidence_not_found")
    result = run_analysis(db, evidence)
    return result


@router.post("/verify", response_model=IntegrityResponse)
async def verify_evidence(
    evidence_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> IntegrityResponse:
    saved = await storage.save_upload(file, "temporary")
    try:
        evidence = db.scalar(select(Evidence).where(Evidence.evidence_id == evidence_id))
        result = record_integrity_result(db, evidence, saved["sha256"], user.id)
        return IntegrityResponse(
            status=result.status,
            evidence_id=result.evidence_id,
            uploaded_sha256=result.uploaded_sha256,
            original_sha256=evidence.sha256 if evidence else None,
            message=result.message,
        )
    finally:
        saved["path"].unlink(missing_ok=True)


@router.get("/{evidence_id}", response_model=EvidenceResponse)
def get_evidence(evidence_id: str, db: Session = Depends(get_db), _: User = Depends(current_user)) -> Evidence:
    evidence = db.scalar(select(Evidence).where(Evidence.evidence_id == evidence_id))
    if not evidence:
        raise AppError("Evidence not found.", 404, "evidence_not_found")
    return evidence


@router.get("/{evidence_id}/history")
def evidence_history(evidence_id: str, db: Session = Depends(get_db), _: User = Depends(current_user)) -> dict:
    events = db.scalars(
        select(CustodyEvent).where(CustodyEvent.evidence_id == evidence_id).order_by(CustodyEvent.block_index)
    ).all()
    return {"evidence_id": evidence_id, "events": [
        {"block_index": e.block_index, "action": e.action, "actor": e.actor, "evidence_hash": e.evidence_hash, "previous_hash": e.previous_hash, "block_hash": e.block_hash, "timestamp": e.timestamp}
        for e in events
    ]}
