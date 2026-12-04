"""Failure-classification baseline for AI4I-like tabular data."""
import argparse
import json
from pathlib import Path


def train(csv_path: str, target: str, output_dir: str) -> dict:
    import pandas as pd

    from ml.common.evaluation.classification import fit_classification_candidates
    from ml.common.utilities.labels import normalize_binary_labels
    from ml.predictive_maintenance.features.tabular import numeric_features, write_inspection_report

    frame = pd.read_csv(csv_path)
    write_inspection_report(frame, target, "artifacts/metrics/predictive_maintenance_ai4i_inspection.json")
    excluded = ("UDI", "UID", "Product ID", "Type", "TWF", "HDF", "PWF", "OSF", "RNF")
    X, raw_y = numeric_features(frame, target, exclude=excluded)
    y = normalize_binary_labels(raw_y)
    manifest = fit_classification_candidates(
        X=X,
        y=y,
        output_dir=output_dir,
        prefix="maintenance_failure",
        dataset_id="uci-ai4i-2020",
        dataset_version="2020",
        feature_names=list(X.columns),
        module="predictive_maintenance",
    )
    manifest["excluded_columns"] = list(excluded)
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    (Path(output_dir) / "run_manifest.json").write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True)
    parser.add_argument("--target", default="Machine failure")
    parser.add_argument("--output", default="artifacts/models/predictive_maintenance")
    args = parser.parse_args()
    print(json.dumps(train(args.data, args.target, args.output), indent=2))
