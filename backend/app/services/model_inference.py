"""Safe, cached inference for explicitly registered local artifacts."""
from __future__ import annotations

import hashlib
import re
from threading import Lock

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.config import PROJECT_ROOT
from backend.app.core.exceptions import AppError
from backend.app.database.models import ModelRegistry, ModelVersion

MODEL_ROOT = (PROJECT_ROOT / "artifacts/models").resolve()
_CACHE: dict[str, tuple[float, object]] = {}
_CACHE_LOCK = Lock()


def _safe_name(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]", "_", str(value)) or "feature"


def _registered(db: Session, model_id: str) -> tuple[ModelRegistry, ModelVersion]:
    registry = db.scalar(select(ModelRegistry).where(ModelRegistry.model_id == model_id))
    if not registry:
        raise AppError("No validated model is registered for this task.", 503, "model_unavailable")
    version = db.scalar(
        select(ModelVersion)
        .where(ModelVersion.model_id == registry.id, ModelVersion.status == "validated")
        .order_by(ModelVersion.created_at.desc())
    )
    if not version:
        raise AppError("The registered model has no validated version.", 503, "model_unavailable")
    path = (PROJECT_ROOT / version.artifact_path).resolve()
    if MODEL_ROOT not in path.parents or not path.is_file():
        raise AppError("The registered model artifact is missing or outside the approved model store.", 503, "model_artifact_invalid")
    if version.artifact_sha256:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != version.artifact_sha256:
            raise AppError("The registered model artifact checksum does not match.", 503, "model_artifact_invalid")
    return registry, version


def load_registered(db: Session, model_id: str) -> tuple[ModelRegistry, ModelVersion, object]:
    registry, version = _registered(db, model_id)
    path = (PROJECT_ROOT / version.artifact_path).resolve()
    cache_key = f"{model_id}:{version.version}"
    modified = path.stat().st_mtime_ns
    with _CACHE_LOCK:
        cached = _CACHE.get(cache_key)
        if cached and cached[0] == modified:
            return registry, version, cached[1]
        try:
            from joblib import load
        except ImportError as exc:
            raise AppError("ML runtime dependencies are not installed.", 503, "ml_runtime_unavailable") from exc
        model = load(path)
        _CACHE[cache_key] = (modified, model)
        return registry, version, model


def _feature_frame(model, schema: list[str], features: dict) :
    import pandas as pd

    expected = list(getattr(model, "feature_names_in_", []))
    if not expected:
        expected = [_safe_name(name) for name in schema]
    normalized = {_safe_name(key): value for key, value in features.items()}
    values = []
    missing = []
    for original, internal in zip(schema, expected, strict=True):
        value = features.get(original, normalized.get(_safe_name(original), normalized.get(internal)))
        if value is None:
            missing.append(original)
        else:
            values.append(float(value))
    if missing:
        raise AppError(f"Missing model features: {', '.join(missing)}", 422, "feature_schema_mismatch")
    return pd.DataFrame([values], columns=expected)


def predict_classification(db: Session, model_id: str, features: dict, explain: bool = False) -> dict:
    registry, version, model = load_registered(db, model_id)
    schema = (version.feature_schema or {}).get("features", [])
    frame = _feature_frame(model, schema, features)
    probability = float(model.predict_proba(frame)[0, 1])
    predicted = int(model.predict(frame)[0])
    result = {
        "status": "predicted",
        "model_id": registry.model_id,
        "model_version": version.version,
        "algorithm": registry.algorithm,
        "predicted_class": predicted,
        "positive_probability": probability,
        "features": features,
        "limitations": registry.limitations,
    }
    if explain:
        from ml.common.explainability.tree import explain_tree_prediction

        result["explanation"] = explain_tree_prediction(model, frame, list(frame.columns))
    return result


def predict_anomaly(db: Session, model_id: str, features: dict) -> dict:
    registry, version, model = load_registered(db, model_id)
    schema = (version.feature_schema or {}).get("features", [])
    frame = _feature_frame(model, schema, features)
    predicted = int(model.predict(frame)[0])
    score = float(model.decision_function(frame)[0])
    return {
        "status": "predicted",
        "model_id": registry.model_id,
        "model_version": version.version,
        "algorithm": registry.algorithm,
        "is_anomaly": predicted == -1,
        "anomaly_score": score,
        "score_semantics": "IsolationForest decision score; not a calibrated failure probability.",
        "limitations": registry.limitations,
    }


def predict_regression(db: Session, model_id: str, features: dict, explain: bool = False) -> dict:
    """Run a registered regression model with the same schema protections."""
    registry, version, model = load_registered(db, model_id)
    schema = (version.feature_schema or {}).get("features", [])
    frame = _feature_frame(model, schema, features)
    prediction = float(model.predict(frame)[0])
    result = {
        "status": "predicted",
        "model_id": registry.model_id,
        "model_version": version.version,
        "algorithm": registry.algorithm,
        "predicted_rul": max(0.0, prediction),
        "features": features,
        "limitations": registry.limitations,
    }
    if explain:
        from ml.common.explainability.tree import explain_tree_prediction

        result["explanation"] = explain_tree_prediction(model, frame, list(frame.columns))
    return result
