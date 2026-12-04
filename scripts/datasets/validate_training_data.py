"""Validate acquired public UCI training datasets without modifying raw files."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    import pandas as pd
    from scipy.io import arff

    ai_path = ROOT / "datasets/raw/predictive_maintenance/uci-ai4i-2020/ai4i2020.csv"
    metropt_path = ROOT / "datasets/raw/predictive_maintenance/uci-metropt-3/MetroPT3(AirCompressor).csv"
    fraud_path = ROOT / "datasets/raw/cybersecurity/credit-card-fraud/creditcard.csv"
    misd_manifest_path = ROOT / "datasets/manifests/misd_labels.csv"
    cmapss_root = ROOT / "datasets/raw/predictive_maintenance/nasa-cmapss"
    phishing_path = ROOT / "datasets/raw/cybersecurity/uci-phishing-websites/Training Dataset.arff"
    ai = pd.read_csv(ai_path)
    metropt = pd.read_csv(metropt_path)
    fraud = pd.read_csv(fraud_path)
    metropt["timestamp"] = pd.to_datetime(metropt["timestamp"], errors="coerce")
    raw, _ = arff.loadarff(phishing_path)
    phishing = pd.DataFrame(raw)
    for column in phishing.select_dtypes(include=["object"]).columns:
        phishing[column] = phishing[column].map(lambda value: value.decode() if isinstance(value, bytes) else value)

    reports = {
        "uci-ai4i-2020": {
            "status": "validated",
            "rows": int(len(ai)),
            "columns": list(ai.columns),
            "missing_cells": int(ai.isna().sum().sum()),
            "duplicate_rows": int(ai.duplicated().sum()),
            "target": "Machine failure",
            "label_counts": {str(k): int(v) for k, v in ai["Machine failure"].value_counts().items()},
            "raw_file_sha256": _sha256(ai_path),
        },
        "uci-phishing-websites": {
            "status": "validated",
            "rows": int(len(phishing)),
            "columns": list(phishing.columns),
            "missing_cells": int(phishing.isna().sum().sum()),
            "duplicate_rows": int(phishing.duplicated().sum()),
            "target": "Result",
            "label_counts": {str(k): int(v) for k, v in phishing["Result"].value_counts().items()},
            "raw_file_sha256": _sha256(phishing_path),
        },
        "uci-metropt-3": {
            "status": "validated",
            "rows": int(len(metropt)),
            "columns": list(metropt.columns),
            "missing_cells": int(metropt.isna().sum().sum()),
            "duplicate_rows": int(metropt.duplicated().sum()),
            "target": "Failure intervals published by UCI; derived at 5-minute window level",
            "timestamp_min": metropt["timestamp"].min(),
            "timestamp_max": metropt["timestamp"].max(),
            "raw_file_sha256": _sha256(metropt_path),
        },
        "nasa-cmapss": {
            "status": "validated",
            "train_files": sorted(path.name for path in cmapss_root.glob("train_FD*.txt")),
            "test_files": sorted(path.name for path in cmapss_root.glob("test_FD*.txt")),
            "rul_files": sorted(path.name for path in cmapss_root.glob("RUL_FD*.txt")),
            "train_rows": {path.name: int(sum(1 for _ in path.open(encoding="utf-8"))) for path in sorted(cmapss_root.glob("train_FD*.txt"))},
            "source_archive_sha256": _sha256(cmapss_root / "CMAPSSData.zip"),
        },
        "credit-card-fraud": {
            "status": "validated",
            "rows": int(len(fraud)),
            "columns": list(fraud.columns),
            "missing_cells": int(fraud.isna().sum().sum()),
            "duplicate_rows": int(fraud.duplicated().sum()),
            "target": "Class",
            "label_counts": {str(k): int(v) for k, v in fraud["Class"].value_counts().items()},
            "raw_file_sha256": _sha256(fraud_path),
        },
        "misd-splicing": {
            "status": "validated",
            "rows": sum(1 for _ in misd_manifest_path.open(encoding="utf-8")) - 1,
            "authentic_rows": int((pd.read_csv(misd_manifest_path)["label"] == 0).sum()),
            "spliced_rows": int((pd.read_csv(misd_manifest_path)["label"] == 1).sum()),
            "manifest_path": str(misd_manifest_path.relative_to(ROOT)),
            "archive_sha256": _sha256(ROOT / "datasets/raw/digital_evidence/misd/Dataset.zip"),
        },
    }
    destination = ROOT / "datasets/manifests/validated_datasets.json"
    destination.write_text(json.dumps(reports, indent=2, default=str), encoding="utf-8")
    print(json.dumps(reports, indent=2, default=str))
    return 0


def _sha256(path: Path) -> str:
    import hashlib

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


if __name__ == "__main__":
    raise SystemExit(main())
