"""Verify local dataset folders against manifest metadata without overwriting data."""
import hashlib
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "datasets/manifests/datasets.yaml"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    data = yaml.safe_load(MANIFEST.read_text(encoding="utf-8")) or {}
    report = []
    for entry in (item for group in data.values() for item in group):
        path = ROOT / entry["raw_path"]
        files = sorted(p for p in path.rglob("*") if p.is_file()) if path.is_dir() else []
        acquisition_path = path / "acquisition.json"
        acquisition = json.loads(acquisition_path.read_text(encoding="utf-8")) if acquisition_path.is_file() else {}
        archive_path = path / acquisition.get("archive", "") if acquisition.get("archive") else None
        actual = sha256(archive_path) if archive_path and archive_path.is_file() else None
        expected = acquisition.get("archive_sha256") or entry.get("checksum")
        report.append({
            "dataset_id": entry["dataset_id"],
            "exists": path.is_dir(),
            "file_count": len(files),
            "archive_sha256": actual,
            "verified": bool(expected and actual and expected.lower() == actual.lower()),
        })
    output = ROOT / "datasets/manifests/verification_report.json"
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    for row in report:
        print(f"{row['dataset_id']}: {'present' if row['exists'] else 'missing'} ({row['file_count']} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
