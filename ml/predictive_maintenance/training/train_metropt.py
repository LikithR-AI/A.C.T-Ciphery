"""Train MetroPT-3 failure-window classifiers using publisher-derived labels."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def train(
    csv_path: str,
    output_dir: str = "artifacts/models/predictive_maintenance",
    window: str = "5min",
) -> dict:
    import pandas as pd

    from ml.common.evaluation.classification import fit_classification_candidates
    from ml.common.utilities.labels import normalize_binary_labels
    from ml.predictive_maintenance.data.metropt import (
        failure_interval_metadata,
        make_feature_windows,
    )

    features, labels, timestamps = make_feature_windows(csv_path, window)
    if labels.nunique() < 2:
        raise ValueError("MetroPT-3 label derivation produced only one class")
    manifest = fit_classification_candidates(
        X=features,
        y=normalize_binary_labels(labels),
        output_dir=output_dir,
        prefix="metropt_failure",
        dataset_id="uci-metropt-3",
        dataset_version="published",
        feature_names=list(features.columns),
        module="predictive_maintenance",
        time_order=timestamps,
        time_test_start=pd.Timestamp("2020-07-01"),
        manifest_name="run_manifest_metropt.json",
    )
    manifest.update({
        "source_format": "MetroPT3(AirCompressor).csv",
        "window": window,
        "chronological_test_start": "2020-07-01T00:00:00",
        "label_provenance": "UCI-published failure intervals; positive if a window overlaps an interval.",
        "failure_intervals": failure_interval_metadata(),
        "rows_after_windowing": int(len(features)),
        "positive_windows": int(labels.sum()),
        "negative_windows": int((labels == 0).sum()),
    })
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "run_manifest_metropt.json").write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True)
    parser.add_argument("--output", default="artifacts/models/predictive_maintenance")
    parser.add_argument("--window", default="5min")
    args = parser.parse_args()
    print(json.dumps(train(args.data, args.output, args.window), indent=2))
