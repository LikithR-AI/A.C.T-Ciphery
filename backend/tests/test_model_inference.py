from pathlib import Path

import pytest

from backend.app.database.session import SessionLocal
from backend.app.services.model_inference import predict_anomaly, predict_classification

pytestmark = pytest.mark.skipif(
    not Path("data/act_forensics_backend.db").exists()
    or not Path("artifacts/models/predictive_maintenance/maintenance_failure_best.joblib").exists(),
    reason="Verified local model artifacts are not present in a clean checkout",
)


def test_registered_maintenance_models_infer():
    features = {
        "Air temperature [K]": 300.0,
        "Process temperature [K]": 310.0,
        "Rotational speed [rpm]": 1500,
        "Torque [Nm]": 40.0,
        "Tool wear [min]": 100.0,
    }
    with SessionLocal() as db:
        classification = predict_classification(db, "maintenance_failure_best", features)
        anomaly = predict_anomaly(db, "maintenance_anomaly", features)
    assert classification["status"] == "predicted"
    assert 0 <= classification["positive_probability"] <= 1
    assert anomaly["status"] == "predicted"
    assert isinstance(anomaly["is_anomaly"], bool)
