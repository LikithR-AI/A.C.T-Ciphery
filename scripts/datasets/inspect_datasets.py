"""Print lightweight, non-destructive dataset inventory information."""
import csv
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "datasets/manifests/datasets.yaml"


def main() -> int:
    data = yaml.safe_load(MANIFEST.read_text(encoding="utf-8")) or {}
    report = []
    for entry in (item for group in data.values() for item in group):
        path = ROOT / entry["raw_path"]
        files = sorted(p for p in path.rglob("*") if p.is_file()) if path.is_dir() else []
        visible_files = [file for file in files if not file.name.startswith(".")]
        sample = next(
            (file for file in visible_files if file.suffix.lower() in {".csv", ".arff", ".txt"}),
            visible_files[0] if visible_files else None,
        )
        columns = []
        if sample and sample.suffix.lower() in {".csv", ".arff"}:
            with sample.open("r", encoding="utf-8", errors="replace", newline="") as handle:
                first_line = handle.readline().strip()
                columns = next(csv.reader([first_line]), []) if sample.suffix.lower() == ".csv" else [first_line]
        row = {"dataset_id": entry["dataset_id"], "exists": path.is_dir(), "file_count": len(files), "sample": str(sample) if sample else None, "csv_columns": columns[:50]}
        report.append(row)
        print(json.dumps(row))
    (ROOT / "datasets/manifests/inspection_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
