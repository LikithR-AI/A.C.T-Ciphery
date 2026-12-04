"""Explicit task selector for already validated cybersecurity model artifacts."""
def predict(model_path: str, features: dict, task: str) -> dict:
    if task not in {"phishing_url", "transaction_fraud"}:
        raise ValueError("task must be phishing_url or transaction_fraud")
    from joblib import load
    model = load(model_path)
    values = [[features[name] for name in model.feature_names_in_]]
    probability = float(model.predict_proba(values)[0, 1])
    return {"task": task, "risk_score": probability, "positive": int(probability >= 0.5)}
