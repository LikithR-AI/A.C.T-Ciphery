import csv
import hashlib
from pathlib import Path


def load_image_labels(csv_path: str | Path) -> tuple[list[str], list[int], list[str]]:
    """Load an image manifest and reject missing, duplicate, or invalid rows.

    A ``group``/``source_id`` column is preferred for source-aware splitting.
    Otherwise a conservative filename-derived group is returned and callers
    must document that it is only a fallback.
    """
    paths, labels, groups = [], [], []
    seen_hashes: set[str] = set()
    with Path(csv_path).open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if not row.get("path") or row.get("label") is None:
                raise ValueError("Evidence manifest requires path and label columns")
            path = Path(row["path"])
            if not path.is_file():
                raise FileNotFoundError(f"Image listed in manifest does not exist: {path}")
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest in seen_hashes:
                raise ValueError(f"Duplicate image content detected in manifest: {path}")
            seen_hashes.add(digest)
            paths.append(str(path))
            labels.append(int(row["label"]))
            group = row.get("group") or row.get("source_id") or path.stem.split("_")[0]
            groups.append(group)
    if len(set(labels)) < 2:
        raise ValueError("Evidence training requires at least two label classes")
    return paths, labels, groups
