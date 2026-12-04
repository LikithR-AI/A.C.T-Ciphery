import hashlib
import json

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.core.permissions import current_user
from backend.app.database.models import PredictionRecord, User
from backend.app.database.session import get_db
from backend.app.schemas.common import PredictionRequest
from backend.app.services.model_inference import (
    predict_anomaly,
    predict_classification,
    predict_regression,
)

router = APIRouter(prefix="/maintenance", tags=["maintenance"])
ALLOWED_CLASSIFIERS = {"maintenance_failure_best", "metropt_failure_best"}


def _record(db: Session, user: User, task: str, features: dict, output: dict) -> dict:
    raw = json.dumps(features, sort_keys=True, default=str).encode()
    db.add(PredictionRecord(module="predictive_maintenance", task=task, input_hash=hashlib.sha256(raw).hexdigest(), output=output, requested_by=user.id))
    db.commit()
    return {
        "module": "predictive_maintenance",
        "task": task,
        "result": output,
        "analysis_basis": "validated_registered_model" if output.get("status") == "predicted" else "model_unavailable",
    }


@router.post("/predict")
def predict(payload: PredictionRequest, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    model_id = payload.model_id or "maintenance_failure_best"
    if model_id not in ALLOWED_CLASSIFIERS:
        return _record(db, user, "failure_classification", payload.features, {"status": "unavailable", "message": "Unsupported maintenance model."})
    try:
        output = predict_classification(db, model_id, payload.features, payload.explain)
    except Exception as exc:
        output = {"status": "unavailable", "message": str(exc)}
    return _record(db, user, "failure_classification", payload.features, output)


@router.post("/anomaly-detection")
def anomaly_detection(payload: PredictionRequest, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    try:
        output = predict_anomaly(db, "maintenance_anomaly", payload.features)
    except Exception as exc:
        output = {"status": "unavailable", "message": str(exc)}
    return _record(db, user, "anomaly_detection", payload.features, output)


@router.post("/rul")
def rul(payload: PredictionRequest, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    try:
        output = predict_regression(db, "maintenance_rul_best", payload.features, payload.explain)
    except Exception as exc:
        output = {"status": "unavailable", "message": str(exc)}
    return _record(db, user, "remaining_useful_life", payload.features, output)
