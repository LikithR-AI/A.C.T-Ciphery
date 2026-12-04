"""Register only locally produced, manifest-backed model artifacts."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import select

from backend.app.config import PROJECT_ROOT
from backend.app.database.models import Experiment, ModelRegistry, ModelVersion
from backend.app.database.session import SessionLocal, init_database

ARTIFACT_ROOT = (PROJECT_ROOT / "artifacts/models").resolve()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def register_manifest(path: Path) -> str:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("registerable") is False:
        return f"Skipped {payload.get('model_id', path.name)} (manifest marked non-registerable)"
    artifact = (PROJECT_ROOT / payload["artifact_path"]).resolve()
    if ARTIFACT_ROOT not in artifact.parents or not artifact.is_file():
        raise ValueError(f"Artifact is missing or outside the approved model root: {artifact}")
    model_id = payload["model_id"]
    version = f"1.0.0+{_sha256(artifact)[:12]}"
    db = SessionLocal()
    try:
        registry = db.scalar(select(ModelRegistry).where(ModelRegistry.model_id == model_id))
        if not registry:
            registry = ModelRegistry(
                model_id=model_id,
                name=model_id,
                module=payload.get("module", "unknown"),
                task=payload.get("task", "unknown"),
                algorithm=payload.get("algorithm", "unknown"),
                dataset_id=payload.get("dataset_id", ""),
                dataset_version=payload.get("dataset_version", ""),
                description="Validated local research baseline.",
                intended_use="Research and controlled internal evaluation only.",
                limitations=payload.get("limitations", "Not validated for production or courtroom conclusions."),
            )
            db.add(registry)
            db.flush()
        else:
            registry.name = payload.get("name", registry.name or model_id)
            registry.module = payload.get("module", registry.module)
            registry.task = payload.get("task", registry.task)
            registry.algorithm = payload.get("algorithm", registry.algorithm)
            registry.dataset_id = payload.get("dataset_id", registry.dataset_id)
            registry.dataset_version = payload.get("dataset_version", registry.dataset_version)
        existing = db.scalar(select(ModelVersion).where(ModelVersion.model_id == registry.id, ModelVersion.version == version))
        for prior in db.scalars(select(ModelVersion).where(ModelVersion.model_id == registry.id, ModelVersion.status == "validated")).all():
            if prior.version != version:
                prior.status = "superseded"
        if not existing:
            existing = ModelVersion(
                model_id=registry.id,
                version=version,
                artifact_path=str(artifact.relative_to(PROJECT_ROOT)),
                artifact_sha256=_sha256(artifact),
                feature_schema={"features": payload.get("feature_schema", payload.get("features", []))},
                training_config={
                    "random_seed": payload.get("random_seed"),
                    "split_strategy": payload.get("split_strategy"),
                    "source_format": payload.get("source_format"),
                },
                metrics=payload.get("metrics", {}),
                dataset_manifest_ref=payload.get("dataset_id", ""),
                status="validated",
            )
            db.add(existing)
        else:
            existing.feature_schema = {"features": payload.get("feature_schema", payload.get("features", []))}
            existing.artifact_sha256 = _sha256(artifact)
            existing.training_config = {
                "random_seed": payload.get("random_seed"),
                "split_strategy": payload.get("split_strategy"),
                "source_format": payload.get("source_format"),
            }
            existing.metrics = payload.get("metrics", existing.metrics or {})
        experiment_id = f"{model_id}-{version}"
        experiment = db.scalar(select(Experiment).where(Experiment.experiment_id == experiment_id))
        if not experiment:
            db.add(Experiment(
                experiment_id=experiment_id,
                module=payload.get("module", "unknown"),
                dataset_version=f"{payload.get('dataset_id', '')}:{payload.get('dataset_version', '')}",
                config={"algorithm": payload.get("algorithm"), "random_seed": payload.get("random_seed"), "split_strategy": payload.get("split_strategy")},
                metrics=payload.get("metrics", {}),
            ))
        db.commit()
        return f"{model_id} {version}"
    finally:
        db.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", action="append", type=Path)
    args = parser.parse_args()
    init_database()
    manifests = args.manifest or sorted(ARTIFACT_ROOT.glob("*/run_manifest*.json"))
    if not manifests:
        print("No model manifests found; nothing registered.")
        return 2
    for manifest in manifests:
        print(register_manifest(manifest))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
