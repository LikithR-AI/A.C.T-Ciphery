"""Inference wrapper for a validated maintenance classifier."""
def predict(model_path: str, features: dict) -> dict:
    from joblib import load
    model = load(model_path)
    values = [[features[name] for name in model.feature_names_in_]]
    probability = float(model.predict_proba(values)[0, 1])
    return {"failure_probability": probability, "predicted_failure": int(probability >= 0.5)}
