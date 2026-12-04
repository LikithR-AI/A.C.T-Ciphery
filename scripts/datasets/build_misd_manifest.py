"""Build a source-aware image-label manifest for the open MISD release."""
from __future__ import annotations

import csv
import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATASET_ROOT = ROOT / "datasets/raw/digital_evidence/misd/Dataset"
OUTPUT = ROOT / "datasets/manifests/misd_labels.csv"
REPORT = ROOT / "datasets/manifests/misd_manifest_report.json"

SOURCE_TOKEN = re.compile(r"(?:ani|nat|art|cha|arc|pla|sec|ind|txt)_?\d+", re.IGNORECASE)


class DisjointSet:
    def __init__(self, size: int):
        self.parent = list(range(size))

    def find(self, value: int) -> int:
        while self.parent[value] != value:
            self.parent[value] = self.parent[self.parent[value]]
            value = self.parent[value]
        return value

    def union(self, left: int, right: int) -> None:
        left_root, right_root = self.find(left), self.find(right)
        if left_root != right_root:
            self.parent[right_root] = left_root


def _source_tokens(path: Path) -> set[str]:
    return {token.lower().replace("_", "") for token in SOURCE_TOKEN.findall(path.stem)}


def main() -> int:
    import json

    rows = []
    hashes: set[str] = set()
    duplicate_paths = []
    for folder, label in (("Au", 0), ("Sp", 1)):
        for path in sorted((DATASET_ROOT / folder).glob("*")):
            if path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
                continue
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest in hashes:
                duplicate_paths.append(str(path.relative_to(ROOT)))
                continue
            hashes.add(digest)
            rows.append({"path": str(path.relative_to(ROOT)), "label": label, "tokens": _source_tokens(path)})

    groups = DisjointSet(len(rows))
    token_owner: dict[str, int] = {}
    for index, row in enumerate(rows):
        for token in row["tokens"]:
            if token in token_owner:
                groups.union(index, token_owner[token])
            else:
                token_owner[token] = index

    roots = {groups.find(index) for index in range(len(rows))}
    group_ids = {root: f"misd-source-group-{number:04d}" for number, root in enumerate(sorted(roots), 1)}
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["path", "label", "group"])
        writer.writeheader()
        for index, row in enumerate(rows):
            writer.writerow({"path": row["path"], "label": row["label"], "group": group_ids[groups.find(index)]})

    report = {
        "dataset_id": "misd-splicing",
        "rows": len(rows),
        "authentic_rows": sum(row["label"] == 0 for row in rows),
        "spliced_rows": sum(row["label"] == 1 for row in rows),
        "source_aware_groups": len(group_ids),
        "exact_duplicate_rows_excluded": duplicate_paths,
        "grouping": "Connected components over source identifiers parsed from authentic and spliced filenames.",
    }
    REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
