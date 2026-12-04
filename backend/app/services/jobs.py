"""Persistent local background-job mechanism, extensible to Celery later."""
from __future__ import annotations

import threading
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select

from backend.app.config import PROJECT_ROOT
from backend.app.database.models import TrainingJob
from backend.app.database.session import SessionLocal

ALLOWED_MODULES = {
    "digital_evidence": "ml.digital_evidence.training.train",
    "digital_evidence_cnn": "ml.digital_evidence.training.train_cnn",
    "predictive_maintenance": "ml.predictive_maintenance.training.train",
    "predictive_maintenance_rul": "ml.predictive_maintenance.training.train_rul",
    "cybersecurity_url": "ml.cybersecurity.training.train_url",
    "cybersecurity_fraud": "ml.cybersecurity.training.train_fraud",
}


def _run(job_id: str) -> None:
    db = SessionLocal()
    try:
        job = db.scalar(select(TrainingJob).where(TrainingJob.job_id == job_id))
        if not job:
            return
        job.status = "running"
        job.started_at = datetime.now(timezone.utc)
        db.commit()
        from backend.app.api.v1.datasets import load_manifest

        entry = next((item for item in load_manifest() if item.get("dataset_id") == job.dataset_id), None)
        if not entry:
            raise ValueError("Dataset is not present in the approved manifest.")
        dataset_root = (PROJECT_ROOT / entry["raw_path"]).resolve()
        if PROJECT_ROOT.resolve() not in dataset_root.parents or not dataset_root.is_dir():
            raise FileNotFoundError(f"Dataset directory is not available: {dataset_root}")
        configured_file = (job.config or {}).get("data_file")
        data_file = (dataset_root / configured_file).resolve() if configured_file else next(dataset_root.rglob("*.csv"), None)
        if job.module == "predictive_maintenance_rul" and not configured_file:
            data_file = dataset_root
        if data_file is None or (data_file != dataset_root and dataset_root not in data_file.parents) or not data_file.exists():
            raise FileNotFoundError("The authorized training input was not found under the dataset directory.")

        output_dir = PROJECT_ROOT / "artifacts" / "models" / (
            "cybersecurity" if job.module.startswith("cybersecurity") else job.module.replace("_rul", "")
        )
        if job.module == "digital_evidence":
            from ml.digital_evidence.training.train import train
            metrics = train(str(data_file), str(output_dir))
        elif job.module == "digital_evidence_cnn":
            from ml.digital_evidence.training.train_cnn import train
            metrics = train(str(data_file), str(output_dir), **(job.config or {}))
        elif job.module == "predictive_maintenance":
            from ml.predictive_maintenance.training.train import train
            metrics = train(str(data_file), (job.config or {}).get("target", "Machine failure"), str(output_dir))
        elif job.module == "predictive_maintenance_rul":
            from ml.predictive_maintenance.training.train_rul import train
            metrics = train(str(dataset_root), (job.config or {}).get("target", "RUL"), str(output_dir))
        elif job.module == "cybersecurity_url":
            from ml.cybersecurity.training.train_url import train
            metrics = train(str(data_file), (job.config or {}).get("target", "label"), str(output_dir))
        elif job.module == "cybersecurity_fraud":
            from ml.cybersecurity.training.train_fraud import train
            metrics = train(str(data_file), (job.config or {}).get("target", "Class"), str(output_dir))
        else:  # pragma: no cover - request schema prevents this
            raise ValueError("Unsupported training module.")
        manifest = output_dir / "run_manifest.json"
        if manifest.is_file():
            from scripts.training.register_models import register_manifest

            register_manifest(manifest)
        job.status = "succeeded"
        job.message = f"Training completed. Metrics: {metrics}"
        job.finished_at = datetime.now(timezone.utc)
        db.commit()
    except Exception as exc:  # pragma: no cover - defensive worker boundary
        job = db.scalar(select(TrainingJob).where(TrainingJob.job_id == job_id))
        if job:
            job.status = "failed"
            job.message = f"Worker error: {exc}"
            job.finished_at = datetime.now(timezone.utc)
            db.commit()
    finally:
        db.close()


def enqueue_training(db, module: str, dataset_id: str, config: dict, created_by: int) -> TrainingJob:
    job = TrainingJob(job_id=f"JOB-{uuid4().hex[:12].upper()}", module=module, dataset_id=dataset_id, config=config, created_by=created_by)
    db.add(job)
    db.commit()
    db.refresh(job)
    threading.Thread(target=_run, args=(job.job_id,), daemon=True).start()
    return job
