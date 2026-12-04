"""Optional Isolation Forest anomaly workflow for transaction features."""
import argparse
import json
from pathlib import Path


def train(csv_path: str, output_dir: str, target: str = "Class") -> dict:
    import pandas as pd
    from joblib import dump
    from sklearn.ensemble import IsolationForest

    from ml.common.evaluation.metrics import classification_metrics

    frame = pd.read_csv(csv_path)
    if target not in frame:
        raise ValueError(f"Transaction anomaly detection requires the {target} label for evaluation")
    y = frame[target].astype(int)
    numeric = frame.drop(columns=[target]).select_dtypes(include="number").fillna(0)
    if "Time" in numeric:
        order = numeric["Time"].sort_values().index
        numeric = numeric.loc[order].reset_index(drop=True)
        y = y.loc[order].reset_index(drop=True)
    else:
        numeric = numeric.reset_index(drop=True)
        y = y.reset_index(drop=True)
    X = numeric
    if X.empty:
        raise ValueError("Transaction anomaly detection requires numeric columns")
    cut = max(1, min(len(X) - 1, int(len(X) * 0.8)))
    x_train, x_test = X.iloc[:cut], X.iloc[cut:]
    y_test = y.iloc[cut:]
    model = IsolationForest(contamination="auto", random_state=42, n_jobs=2)
    model.fit(x_train)
    predicted = (model.predict(x_test) == -1).astype(int)
    anomaly_scores = -model.decision_function(x_test)
    metrics = classification_metrics(y_test, predicted, anomaly_scores)
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    artifact = destination / "transaction_anomaly.joblib"
    dump(model, artifact)
    metadata = {
        "model_id": "transaction_anomaly",
        "module": "cybersecurity",
        "task": "transaction_anomaly_detection",
        "algorithm": "isolation_forest",
        "features": list(X.columns),
        "artifact_path": str(artifact),
        "dataset_id": "credit-card-fraud",
        "dataset_version": "published",
        "score_semantics": "IsolationForest decision score; not a calibrated fraud probability.",
        "metrics": metrics,
        "train_rows": int(len(x_train)),
        "test_rows": int(len(x_test)),
        "split_strategy": "chronological holdout; labels used only for evaluation",
    }
    payload = json.dumps(metadata, indent=2)
    (destination / "transaction_anomaly_manifest.json").write_text(payload, encoding="utf-8")
    (destination / "run_manifest_transaction_anomaly.json").write_text(payload, encoding="utf-8")
    return metadata


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True)
    parser.add_argument("--output", default="artifacts/models/cybersecurity")
    parser.add_argument("--target", default="Class")
    args = parser.parse_args()
    print(json.dumps(train(args.data, args.output, args.target), indent=2))
