"""Separate Isolation Forest anomaly-detection workflow."""
import argparse
import json
from pathlib import Path


def train(csv_path: str, output_dir: str) -> dict:
    import pandas as pd
    from joblib import dump
    from sklearn.ensemble import IsolationForest
    from sklearn.model_selection import train_test_split

    from ml.common.evaluation.metrics import classification_metrics
    from ml.common.utilities.labels import normalize_binary_labels

    frame = pd.read_csv(csv_path)
    excluded = {"Machine failure", "TWF", "HDF", "PWF", "OSF", "RNF", "UDI", "UID"}
    X = frame.drop(columns=[column for column in excluded if column in frame], errors="ignore")
    X = X.select_dtypes(include="number").replace([float("inf"), float("-inf")], pd.NA).fillna(0)
    if X.empty:
        raise ValueError("Anomaly detection requires numeric sensor columns")
    if "Machine failure" not in frame:
        raise ValueError("AI4I anomaly detection requires the Machine failure label for evaluation")
    y = normalize_binary_labels(frame["Machine failure"])
    train_idx, test_idx = train_test_split(range(len(X)), test_size=0.2, random_state=42)
    x_train = X.iloc[train_idx]
    x_test = X.iloc[test_idx]
    y_test = y.iloc[test_idx]
    model = IsolationForest(contamination="auto", random_state=42)
    model.fit(x_train)
    predicted = (model.predict(x_test) == -1).astype(int)
    anomaly_scores = -model.decision_function(x_test)
    metrics = classification_metrics(y_test, predicted, anomaly_scores)
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    dump(model, destination / "isolation_forest.joblib")
    metadata = {
        "model_id": "maintenance_anomaly",
        "module": "predictive_maintenance",
        "algorithm": "isolation_forest",
        "dataset_id": "uci-ai4i-2020",
        "dataset_version": "2020",
        "artifact_path": str(destination / "isolation_forest.joblib"),
        "features": list(X.columns),
        "task": "anomaly_detection",
        "contamination": "auto",
        "metrics": metrics,
        "train_rows": int(len(x_train)),
        "test_rows": int(len(x_test)),
        "split_strategy": "deterministic random holdout; labels used only for evaluation",
        "score_semantics": "IsolationForest decision score; not a calibrated failure probability.",
    }
    (destination / "anomaly_schema.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    (destination / "run_manifest_anomaly.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True)
    parser.add_argument("--output", default="artifacts/models/predictive_maintenance")
    args = parser.parse_args()
    print(json.dumps(train(args.data, args.output), indent=2))
