"""Repair portable paths in the legacy DB and optionally import a report.

The default mode is a dry run. `--apply` updates only records whose basename
maps unambiguously to a file already present under the project uploads folder.
The database backup must be taken before applying changes.
"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "data/act_forensics.db"
UPLOADS = ROOT / "static/uploads"


def main(apply: bool) -> int:
    connection = sqlite3.connect(DB)
    rows = connection.execute("SELECT evidence_id, file_path FROM evidence ORDER BY id").fetchall()
    updates = []
    for evidence_id, file_path in rows:
        basename = Path(str(file_path).replace("\\", "/")).name
        matches = list(UPLOADS.glob(f"*_{basename}")) + list(UPLOADS.glob(basename))
        unique = {path.resolve() for path in matches if path.is_file()}
        if len(unique) == 1:
            path = next(iter(unique)).relative_to(ROOT).as_posix()
            updates.append((path, evidence_id))
            print(f"{evidence_id}: {file_path} -> {path}")
        else:
            print(f"{evidence_id}: no unambiguous local match for {basename}")
    if apply:
        connection.executemany("UPDATE evidence SET file_path = ? WHERE evidence_id = ?", updates)
        connection.commit()
        print(f"Applied {len(updates)} path repair(s) to {DB}")
    else:
        print(f"Dry run: {len(updates)} repair(s) available; rerun with --apply after reviewing.")
    connection.close()
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    raise SystemExit(main(parser.parse_args().apply))
