from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.config import settings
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

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("/generate")
def generate_report(payload: ReportRequest, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    report_id = f"RPT-{uuid4().hex[:12].upper()}"
    path = settings.storage_root / "evidence" / f"{report_id}.txt"
    evidence = db.scalars(select(Evidence).order_by(Evidence.created_at.desc())).all()
    models = db.scalars(select(ModelRegistry).order_by(ModelRegistry.created_at.desc())).all()
    predictions = db.scalars(select(PredictionRecord).order_by(PredictionRecord.created_at.desc())).all()
    with path.open("w", encoding="utf-8") as handle:
        handle.write("A.C.T. FORENSICS REPORT\n")
        handle.write(f"Title: {payload.title}\nType: {payload.report_type}\n")
        handle.write("\nEvidence (probabilistic findings; not definitive forensic conclusions):\n")
        for item in evidence:
            handle.write(f"- {item.evidence_id} {item.original_filename} {item.sha256} {item.analysis_status}\n")
        handle.write("\nRegistered model results:\n")
        for model in models:
            versions = db.scalars(select(ModelVersion).where(ModelVersion.model_id == model.id, ModelVersion.status == "validated")).all()
            handle.write(f"- {model.model_id} | {model.algorithm} | dataset={model.dataset_id}:{model.dataset_version} | limitations={model.limitations}\n")
            for version in versions:
                handle.write(f"  version={version.version} metrics={version.metrics}\n")
        handle.write("\nRecorded predictions (model outputs are not verified conclusions):\n")
        for prediction in predictions:
            handle.write(
                f"- {prediction.module}/{prediction.task} model={prediction.model_version or 'unavailable'} "
                f"input_hash={prediction.input_hash} output={prediction.output}\n"
            )
    report = Report(report_id=report_id, title=payload.title, report_type=payload.report_type, storage_key=f"evidence/{report_id}.txt", generated_by=user.id)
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
    path = (settings.storage_root / report.storage_key).resolve()
    if settings.storage_root.resolve() not in path.parents or not path.is_file():
        raise AppError("Report file is missing.", 404, "report_file_missing")
    return FileResponse(path, media_type="text/plain", filename=Path(path).name)
