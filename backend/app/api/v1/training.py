from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.permissions import require_roles
from backend.app.database.models import TrainingJob, User
from backend.app.database.session import get_db
from backend.app.schemas.common import JobResponse, TrainingRequest
from backend.app.services.jobs import enqueue_training

router = APIRouter(prefix="/training", tags=["training"])


@router.post("/start", response_model=JobResponse, status_code=202)
def start_training(payload: TrainingRequest, db: Session = Depends(get_db), user: User = Depends(require_roles("admin", "researcher"))) -> TrainingJob:
    return enqueue_training(db, payload.module, payload.dataset_id, payload.config, user.id)


@router.get("/jobs")
def list_jobs(db: Session = Depends(get_db), _: User = Depends(require_roles("admin", "researcher"))) -> dict:
    return {"jobs": [JobResponse.model_validate(j).model_dump() for j in db.scalars(select(TrainingJob).order_by(TrainingJob.created_at.desc())).all()]}


@router.get("/jobs/{job_id}", response_model=JobResponse)
def get_job(job_id: str, db: Session = Depends(get_db), _: User = Depends(require_roles("admin", "researcher"))) -> TrainingJob:
    job = db.scalar(select(TrainingJob).where(TrainingJob.job_id == job_id))
    if not job:
        from backend.app.core.exceptions import AppError
        raise AppError("Training job not found.", 404, "job_not_found")
    return job
