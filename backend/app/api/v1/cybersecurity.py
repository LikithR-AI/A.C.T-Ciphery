import hashlib
import json
from urllib.parse import urlparse

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.core.permissions import current_user
from backend.app.database.models import PredictionRecord, User
from backend.app.database.session import get_db
from backend.app.schemas.common import FraudRequest, URLRequest
from backend.app.services.model_inference import predict_anomaly, predict_classification
from ml.cybersecurity.features.url_features import extract_url_features

router = APIRouter(prefix="/cybersecurity", tags=["cybersecurity"])
ALLOWED_FRAUD_MODELS = {"transaction_fraud_best", "transaction_anomaly"}


def _save(db: Session, user: User, task: str, value: dict, result: dict) -> dict:
    raw = json.dumps(value, sort_keys=True, default=str).encode()
    db.add(PredictionRecord(module="cybersecurity", task=task, input_hash=hashlib.sha256(raw).hexdigest(), output=result, requested_by=user.id))
    db.commit()
    return {
        "task": task,
        "result": result,
        "analysis_basis": "validated_registered_model" if result.get("status") == "predicted" else "model_unavailable_or_heuristic",
    }


@router.post("/analyze-url")
def analyze_url(payload: URLRequest, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    parsed = urlparse(payload.url if "://" in payload.url else f"https://{payload.url}")
    indicators = {
        "https": parsed.scheme == "https",
        "has_host": bool(parsed.hostname),
        "host_length": len(parsed.hostname or ""),
        "at_symbol": "@" in payload.url,
        "punycode": (parsed.hostname or "").startswith("xn--"),
    }
    indicators.update(extract_url_features(payload.url))
    result = {"status": "unavailable", "message": "The validated phishing model requires the offline feature vector; raw URLs are not fetched automatically.", "indicators": indicators}
    if payload.features:
        try:
            result = predict_classification(db, "phishing_url_best", payload.features, payload.explain)
            result["indicators"] = indicators
        except Exception as exc:
            result = {"status": "unavailable", "message": str(exc), "indicators": indicators}
    return _save(db, user, "phishing_url_classification", {"url": payload.url}, result)


@router.post("/predict-fraud")
def predict_fraud(payload: FraudRequest, db: Session = Depends(get_db), user: User = Depends(current_user)) -> dict:
    model_id = payload.model_id or "transaction_fraud_best"
    if model_id not in ALLOWED_FRAUD_MODELS:
        return _save(db, user, "transaction_fraud_classification", payload.features, {"status": "unavailable", "message": "Unsupported fraud model."})
    try:
        if model_id == "transaction_anomaly":
            result = predict_anomaly(db, model_id, payload.features)
        else:
            result = predict_classification(db, model_id, payload.features, payload.explain)
    except Exception as exc:
        result = {"status": "unavailable", "message": str(exc)}
    return _save(db, user, "transaction_fraud_classification", payload.features, result)
