"""Train the digital-evidence traditional-ML baseline.

Expected CSV columns: `path,label`; paths must point to authorized image data.
No model is produced when the dataset is absent or invalid.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def train(
    csv_path: str,
    output_dir: str,
    dataset_id: str = "casia-v2",
    dataset_version: str = "v2.0",
) -> dict:
    import pandas as pd

    from ml.common.evaluation.classification import fit_classification_candidates
    from ml.digital_evidence.data.dataset_loader import load_image_labels
    from ml.digital_evidence.features.image_features import extract_image_features

    manifest = Path(csv_path)
    if not manifest.is_file():
        raise FileNotFoundError(f"Evidence manifest not found: {manifest}")
    paths, labels, groups = load_image_labels(manifest)
    features = [extract_image_features(p) for p in paths]
    names = sorted(features[0])
    X = pd.DataFrame([[row[name] for name in names] for row in features], columns=names)
    manifest = fit_classification_candidates(
        X=X,
        y=pd.Series(labels),
        output_dir=output_dir,
        prefix="digital_evidence",
        dataset_id=dataset_id,
        dataset_version=dataset_version,
        feature_names=names,
        groups=groups,
        module="digital_evidence",
    )
    manifest["duplicate_policy"] = "exact SHA-256 duplicates rejected before split"
    manifest["group_column"] = "group/source_id from manifest, filename prefix fallback"
    manifest["unique_groups"] = len(set(groups))
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    (Path(output_dir) / "run_manifest.json").write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True)
    parser.add_argument("--output", default="artifacts/models/digital_evidence")
    parser.add_argument("--dataset-id", default="casia-v2")
    parser.add_argument("--dataset-version", default="v2.0")
    args = parser.parse_args()
    print(json.dumps(train(args.data, args.output, args.dataset_id, args.dataset_version), indent=2))
