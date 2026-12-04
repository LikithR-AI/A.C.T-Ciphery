"""Optional local MLflow tracking adapter.

Training remains fully functional when MLflow is not installed.  When present,
the adapter uses a local file-backed store unless the caller configures an
explicit ``MLFLOW_TRACKING_URI``.
"""
from __future__ import annotations

import os
from pathlib import Path


def track_run(
    experiment_name: str,
    params: dict,
    metrics: dict,
    artifacts: list[str] | None = None,
) -> dict:
    try:
        import mlflow
    except ImportError:
        return {"status": "not_installed", "experiment": experiment_name}

    tracking_uri = os.getenv("MLFLOW_TRACKING_URI", f"file://{Path('artifacts/mlruns').resolve()}")
    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(experiment_name)
    with mlflow.start_run() as run:
        mlflow.log_params({key: str(value) for key, value in params.items()})
        flat_metrics = {
            key: float(value)
            for key, value in metrics.items()
            if isinstance(value, (int, float))
        }
        mlflow.log_metrics(flat_metrics)
        for artifact in artifacts or []:
            path = Path(artifact)
            if path.is_file():
                mlflow.log_artifact(str(path))
        return {"status": "tracked", "experiment": experiment_name, "run_id": run.info.run_id}
