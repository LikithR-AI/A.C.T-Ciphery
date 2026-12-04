"""Inference entry point for a validated digital-evidence baseline artifact."""
from pathlib import Path


def predict(model_path: str, image_path: str) -> dict:
    from joblib import load

    from ml.digital_evidence.features.image_features import extract_image_features

    model = load(Path(model_path))
    features = extract_image_features(image_path)
    names = sorted(features)
    values = [[features[name] for name in names]]
    probability = float(model.predict_proba(values)[0, 1])
    return {"class": int(probability >= 0.5), "risk_score": probability, "caveat": "Research baseline; not definitive forensic proof."}
