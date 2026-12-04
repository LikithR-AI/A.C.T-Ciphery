from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.exceptions import AppError
from backend.app.core.permissions import current_user
from backend.app.database.models import (
    Evidence,
    ModelRegistry,
    ModelVersion,
    PredictionRecord,
    Report,
    User,
)
from backend.app.database.session import get_db
from backend.app.schemas.common import ReportRequest
from backend.app.storage.local import storage

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("/generate")
def generate_report(payload: ReportRequest, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    report_id = f"RPT-{uuid4().hex[:12].upper()}"
    evidence = db.scalars(select(Evidence).order_by(Evidence.created_at.desc())).all()
    models = db.scalars(select(ModelRegistry).order_by(ModelRegistry.created_at.desc())).all()
    predictions = db.scalars(select(PredictionRecord).order_by(PredictionRecord.created_at.desc())).all()
    lines = ["A.C.T. FORENSICS REPORT", f"Title: {payload.title}", f"Type: {payload.report_type}", "", "Evidence (probabilistic findings; not definitive forensic conclusions):"]
    lines.extend(f"- {item.evidence_id} {item.original_filename} {item.sha256} {item.analysis_status}" for item in evidence)
    lines.append("\nRegistered model results:")
    for model in models:
        versions = db.scalars(select(ModelVersion).where(ModelVersion.model_id == model.id, ModelVersion.status == "validated")).all()
        lines.append(f"- {model.model_id} | {model.algorithm} | dataset={model.dataset_id}:{model.dataset_version} | limitations={model.limitations}")
        lines.extend(f"  version={version.version} metrics={version.metrics}" for version in versions)
    lines.append("\nRecorded predictions (model outputs are not verified conclusions):")
    lines.extend(
        f"- {prediction.module}/{prediction.task} model={prediction.model_version or 'unavailable'} input_hash={prediction.input_hash} output={prediction.output}"
        for prediction in predictions
    )
    saved = storage.save_bytes("\n".join(lines).encode("utf-8"), "reports", f"{report_id}.txt")
    report = Report(report_id=report_id, title=payload.title, report_type=payload.report_type, storage_key=saved["storage_key"], generated_by=user.id)
    db.add(report)
    db.commit()
    return {"report_id": report_id, "title": payload.title, "download_url": f"/api/v1/reports/{report_id}"}


@router.get("")
def list_reports(db: Session = Depends(get_db), _: User = Depends(current_user)) -> dict:
    return {"reports": [{"report_id": r.report_id, "title": r.title, "report_type": r.report_type, "created_at": r.created_at} for r in db.scalars(select(Report).order_by(Report.created_at.desc())).all()]}


@router.get("/{report_id}")
def get_report(report_id: str, db: Session = Depends(get_db), _: User = Depends(current_user)) -> FileResponse:
    report = db.scalar(select(Report).where(Report.report_id == report_id))
    if not report:
        raise AppError("Report not found.", 404, "report_not_found")
    path = storage.resolve(report.storage_key)
    if not path.is_file():
        raise AppError("Report file is missing.", 404, "report_file_missing")
    return FileResponse(path, media_type="text/plain", filename=Path(path).name)
