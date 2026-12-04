"""Phishing URL classifier; this dataset is intentionally separate from fraud."""
import argparse
import json
from pathlib import Path


def train(csv_path: str, target: str, output_dir: str) -> dict:
    from ml.common.evaluation.classification import fit_classification_candidates
    from ml.common.utilities.labels import normalize_binary_labels
    from ml.cybersecurity.data.dataset_loader import load_tabular
    from ml.cybersecurity.features.tabular import numeric_features

    frame = load_tabular(csv_path)
    duplicate_rows = int(frame.duplicated().sum())
    frame = frame.drop_duplicates().reset_index(drop=True)
    X, raw_y = numeric_features(frame, target)
    y = normalize_binary_labels(raw_y)
    manifest = fit_classification_candidates(
        X=X,
        y=y,
        output_dir=output_dir,
        prefix="phishing_url",
        dataset_id="uci-phishing-websites",
        dataset_version="published",
        feature_names=list(X.columns),
        module="cybersecurity",
    )
    manifest["source_format"] = Path(csv_path).suffix.lower().lstrip(".")
    manifest["duplicate_rows_removed_before_split"] = duplicate_rows
    manifest["rows_after_deduplication"] = int(len(frame))
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    (Path(output_dir) / "run_manifest.json").write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True)
    parser.add_argument("--target", default="label")
    parser.add_argument("--output", default="artifacts/models/cybersecurity")
    args = parser.parse_args()
    print(json.dumps(train(args.data, args.target, args.output), indent=2))
