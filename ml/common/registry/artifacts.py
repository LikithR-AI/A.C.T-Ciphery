"""Safe metadata sidecar for trained artifacts.

Inference code should only load artifacts selected by this metadata and verified
by an operator; joblib/pickle files are not trusted input formats.
"""
import json
from datetime import datetime, timezone
from pathlib import Path


def write_artifact_metadata(path: Path, metadata: dict) -> Path:
    sidecar = path.with_suffix(path.suffix + ".json")
    payload = {**metadata, "created_at": datetime.now(timezone.utc).isoformat()}
    sidecar.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    return sidecar


def write_run_manifest(output_dir: str | Path, metadata: dict, filename: str = "run_manifest.json") -> Path:
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    manifest = destination / filename
    payload = {**metadata, "created_at": datetime.now(timezone.utc).isoformat()}
    manifest.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    return manifest
