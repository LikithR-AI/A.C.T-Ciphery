"""Evidence registration, analysis, integrity, and custody services."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.exceptions import AppError
from backend.app.database.models import CustodyEvent, Evidence, IntegrityCheck, utc_now
from backend.app.services.audit import record_audit
from backend.app.storage.local import storage


def _block_hash(index: int, timestamp, evidence_id: str, action: str, actor: str, evidence_hash: str, previous_hash: str) -> str:
    payload = json.dumps(
        {
            "index": index,
            "timestamp": timestamp.isoformat(),
            "evidence_id": evidence_id,
            "action": action,
            "actor": actor,
            "evidence_hash": evidence_hash,
            "previous_hash": previous_hash,
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    return hashlib.sha256(payload).hexdigest()


def append_custody(db: Session, evidence_id: str, action: str, actor: str, evidence_hash: str) -> CustodyEvent:
    previous = db.scalar(select(CustodyEvent).order_by(CustodyEvent.block_index.desc()))
    index = (previous.block_index + 1) if previous else 0
    previous_hash = previous.block_hash if previous else "0" * 64
    timestamp = utc_now()
    block = CustodyEvent(
        block_index=index,
        evidence_id=evidence_id,
        action=action,
        actor=actor,
        evidence_hash=evidence_hash,
        previous_hash=previous_hash,
        block_hash=_block_hash(index, timestamp, evidence_id, action, actor, evidence_hash, previous_hash),
        timestamp=timestamp,
    )
    db.add(block)
    return block


async def register_upload(db: Session, upload, user_id: int) -> Evidence:
    saved = await storage.save_upload(upload, "evidence")
    evidence_id = f"ACT-{uuid4().hex[:12].upper()}"
    evidence = Evidence(
        evidence_id=evidence_id,
        original_filename=Path(upload.filename or "upload.bin").name,
        storage_key=saved["storage_key"],
        media_type=upload.content_type or "application/octet-stream",
        size_bytes=saved["size_bytes"],
        sha256=saved["sha256"],
        uploaded_by=user_id,
    )
    db.add(evidence)
    append_custody(db, evidence_id, "REGISTERED", str(user_id), saved["sha256"])
    record_audit(db, user_id, "evidence.register", "evidence", evidence_id)
    db.commit()
    db.refresh(evidence)
    return evidence


def run_analysis(db: Session, evidence: Evidence) -> Evidence:
    path = storage.resolve(evidence.storage_key)
    if not path.is_file():
        raise AppError("Stored evidence file is missing.", 404, "evidence_file_missing")
    try:
        from forensics import analyze_file

        result = analyze_file(str(path))
        # The legacy engine remains the source of explainable forensic signals.
        # A registered research classifier is additive and is never treated as
        # a replacement for integrity or provenance evidence.
        suffix = path.suffix.lower()
        if suffix in {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}:
            try:
                from backend.app.services.model_inference import predict_classification
                from ml.digital_evidence.features.image_features import extract_image_features

                ml_result = predict_classification(db, "digital_evidence_best", extract_image_features(path))
            except Exception as exc:
                ml_result = {"status": "unavailable", "message": str(exc)}
            if ml_result.get("status") == "predicted":
                ml_result["prediction_label"] = "image manipulation or splicing"
            result["ml_prediction"] = ml_result
            result["analysis_basis"] = "legacy_heuristic_plus_registered_model" if ml_result.get("status") == "predicted" else "legacy_heuristic_only"
        evidence.analysis_result = result
        evidence.analysis_status = "completed"
    except Exception as exc:
        evidence.analysis_status = "failed"
        evidence.analysis_result = {"error": str(exc), "analysis_basis": "legacy_heuristic_engine"}
        db.commit()
        raise AppError("Evidence analysis failed.", 422, "analysis_failed") from exc
    db.commit()
    db.refresh(evidence)
    return evidence


def record_integrity_result(db: Session, evidence: Evidence | None, uploaded_hash: str, user_id: int) -> IntegrityCheck:
    status = "NOT_FOUND" if evidence is None else ("VALID" if evidence.sha256 == uploaded_hash else "TAMPERED")
    message = {
        "NOT_FOUND": "No registered evidence record matched the supplied ID.",
        "VALID": "SHA-256 matches the registered evidence record.",
        "TAMPERED": "SHA-256 does not match the registered evidence record.",
    }[status]
    check = IntegrityCheck(
        evidence_id=evidence.evidence_id if evidence else None,
        uploaded_sha256=uploaded_hash,
        status=status,
        message=message,
        checked_by=user_id,
    )
    db.add(check)
    if evidence:
        append_custody(db, evidence.evidence_id, "VERIFIED", str(user_id), uploaded_hash)
    record_audit(db, user_id, "evidence.verify", "evidence", evidence.evidence_id if evidence else None)
    db.commit()
    return check
