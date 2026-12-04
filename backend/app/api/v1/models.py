from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.permissions import current_user
from backend.app.database.models import ModelRegistry, ModelVersion, User
from backend.app.database.session import get_db

router = APIRouter(prefix="/models", tags=["models"])


@router.get("")
def list_models(db: Session = Depends(get_db), _: User = Depends(current_user)) -> dict:
    return {"models": [{"model_id": m.model_id, "name": m.name, "module": m.module, "task": m.task, "algorithm": m.algorithm, "dataset_id": m.dataset_id, "dataset_version": m.dataset_version, "description": m.description} for m in db.scalars(select(ModelRegistry)).all()]}


@router.get("/{model_id}")
def get_model(model_id: str, db: Session = Depends(get_db), _: User = Depends(current_user)) -> dict:
    model = db.scalar(select(ModelRegistry).where(ModelRegistry.model_id == model_id))
    if not model:
        return {"model_id": model_id, "status": "not_registered"}
    return {"model_id": model.model_id, "name": model.name, "module": model.module, "task": model.task, "algorithm": model.algorithm, "dataset_id": model.dataset_id, "dataset_version": model.dataset_version, "intended_use": model.intended_use, "limitations": model.limitations}


@router.get("/{model_id}/metrics")
def model_metrics(model_id: str, db: Session = Depends(get_db), _: User = Depends(current_user)) -> dict:
    model = db.scalar(select(ModelRegistry).where(ModelRegistry.model_id == model_id))
    if not model:
        return {"model_id": model_id, "metrics": None, "status": "not_registered"}
    versions = db.scalars(select(ModelVersion).where(ModelVersion.model_id == model.id)).all()
    return {"model_id": model_id, "metrics": [{"version": v.version, "metrics": v.metrics, "artifact_sha256": v.artifact_sha256} for v in versions]}


@router.get("/{model_id}/versions")
def model_versions(model_id: str, db: Session = Depends(get_db), _: User = Depends(current_user)) -> dict:
    model = db.scalar(select(ModelRegistry).where(ModelRegistry.model_id == model_id))
    if not model:
        return {"model_id": model_id, "versions": []}
    return {"model_id": model_id, "versions": [{"version": v.version, "status": v.status, "artifact_path": v.artifact_path, "artifact_sha256": v.artifact_sha256, "feature_schema": v.feature_schema, "training_config": v.training_config} for v in db.scalars(select(ModelVersion).where(ModelVersion.model_id == model.id)).all()]}
