"""Download only explicitly permitted public dataset URLs.

The supplied manifest intentionally marks registration/gated sources as manual.
This script never bypasses access controls and extracts archives defensively.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import tarfile
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "datasets/manifests/datasets.yaml"


def _safe_extract_zip(path: Path, destination: Path) -> None:
    destination = destination.resolve()
    with zipfile.ZipFile(path) as archive:
        for member in archive.infolist():
            target = (destination / member.filename).resolve()
            if destination not in target.parents and target != destination:
                raise RuntimeError(f"Unsafe archive member: {member.filename}")
        archive.extractall(destination)


def _safe_extract_tar(path: Path, destination: Path) -> None:
    destination = destination.resolve()
    with tarfile.open(path) as archive:
        for member in archive.getmembers():
            target = (destination / member.name).resolve()
            if destination not in target.parents and target != destination:
                raise RuntimeError(f"Unsafe archive member: {member.name}")
        archive.extractall(destination, filter="data")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(dataset_id: str) -> int:
    data = yaml.safe_load(MANIFEST.read_text(encoding="utf-8")) or {}
    entries = [item for group in data.values() for item in group if item["dataset_id"] == dataset_id]
    if not entries:
        raise SystemExit(f"Dataset {dataset_id!r} is not present in {MANIFEST}")
    entry = entries[0]
    if not entry.get("download_url") or not entry.get("permitted_automated_download"):
        print(f"{dataset_id}: manual acquisition required.\n{entry['access_instructions']}")
        return 2
    destination = ROOT / entry["raw_path"]
    destination.mkdir(parents=True, exist_ok=True)
    archive = destination / (Path(entry["download_url"]).name or f"{dataset_id}.download")
    if archive.exists():
        print(f"Archive already exists: {archive}; refusing to overwrite.")
        return 2
    try:
        with urllib.request.urlopen(entry["download_url"], timeout=30) as response, archive.open("xb") as output:
            shutil.copyfileobj(response, output)
        expected = entry.get("checksum")
        actual = _sha256(archive)
        if expected and expected.lower() != actual.lower():
            archive.unlink(missing_ok=True)
            raise RuntimeError(f"Checksum mismatch: expected {expected}, got {actual}")
        if archive.suffix.lower() == ".zip":
            _safe_extract_zip(archive, destination)
        elif archive.suffix.lower() in {".tar", ".gz", ".tgz", ".bz2", ".xz"}:
            _safe_extract_tar(archive, destination)
        (destination / "acquisition.json").write_text(json.dumps({
            "dataset_id": dataset_id,
            "source_url": entry["download_url"],
            "downloaded_at": datetime.now(timezone.utc).isoformat(),
            "archive": archive.name,
            "archive_sha256": actual,
        }, indent=2), encoding="utf-8")
        print(f"Downloaded and verified {dataset_id}: {actual}")
        return 0
    except Exception:
        archive.unlink(missing_ok=True)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset_id")
    raise SystemExit(download(parser.parse_args().dataset_id))
