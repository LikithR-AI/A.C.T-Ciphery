"""Leakage-aware RUL regression baseline for NASA C-MAPSS-style data."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _nasa_score(y_true, y_pred) -> float:
    """NASA C-MAPSS asymmetric score; early predictions are penalized more."""
    import numpy as np

    delta = np.asarray(y_pred) - np.asarray(y_true)
    penalties = np.where(delta < 0, np.exp(-delta / 13.0) - 1.0, np.exp(delta / 10.0) - 1.0)
    return float(np.sum(penalties))


def train(
    data_path: str,
    target: str = "RUL",
    output_dir: str = "artifacts/models/predictive_maintenance",
    test_size: float = 0.2,
    random_state: int = 42,
) -> dict:
    import pandas as pd
    from joblib import dump
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.linear_model import LinearRegression
    from sklearn.model_selection import GroupShuffleSplit

    from ml.common.evaluation.metrics import regression_metrics
    from ml.predictive_maintenance.data.cmapss import load_cmapss, select_sensor_features

    frame = load_cmapss(data_path, target)
    feature_columns = select_sensor_features(frame)
    if not feature_columns:
        raise ValueError("No non-constant numeric sensor features were found")
    frame[feature_columns] = frame[feature_columns].apply(pd.to_numeric, errors="coerce").fillna(0)
    frame["RUL"] = pd.to_numeric(frame["RUL"], errors="raise")

    groups = frame["unit_id"].astype(str)
    splitter = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=random_state)
    train_idx, test_idx = next(splitter.split(frame[feature_columns], frame["RUL"], groups))
    x_train = frame.iloc[train_idx][feature_columns]
    x_test = frame.iloc[test_idx][feature_columns]
    y_train = frame.iloc[train_idx]["RUL"]
    y_test = frame.iloc[test_idx]["RUL"]

    candidates = {
        "linear_regression": LinearRegression(),
        "random_forest": RandomForestRegressor(
            n_estimators=250, min_samples_leaf=2, random_state=random_state, n_jobs=2
        )
    }
    try:
        from xgboost import XGBRegressor

        candidates["xgboost"] = XGBRegressor(
            n_estimators=300,
            max_depth=5,
            learning_rate=0.05,
            subsample=0.85,
            colsample_bytree=0.85,
            objective="reg:squarederror",
            tree_method="hist",
            n_jobs=2,
            random_state=random_state,
        )
    except ImportError:
        pass

    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    metrics_by_model = {}
    artifact_paths = {}
    for name, model in candidates.items():
        model.fit(x_train, y_train)
        prediction = model.predict(x_test)
        metrics = regression_metrics(y_test, prediction)
        metrics["nasa_score"] = _nasa_score(y_test, prediction)
        metrics["model"] = name
        metrics["train_rows"] = int(len(x_train))
        metrics["test_rows"] = int(len(x_test))
        metrics["train_units"] = int(groups.iloc[train_idx].nunique())
        metrics["test_units"] = int(groups.iloc[test_idx].nunique())
        metrics_by_model[name] = metrics
        artifact = destination / f"maintenance_rul_{name}.joblib"
        dump(model, artifact)
        artifact_paths[name] = str(artifact)

    best_name = min(metrics_by_model, key=lambda name: metrics_by_model[name]["nasa_score"])
    best_artifact = destination / "maintenance_rul_best.joblib"
    dump(candidates[best_name], best_artifact)
    manifest = {
        "model_id": "maintenance_rul_best",
        "module": "predictive_maintenance",
        "task": "remaining_useful_life",
        "algorithm": best_name,
        "dataset_id": "nasa-cmapss" if Path(data_path).is_dir() else "custom-rul-csv",
        "dataset_version": "published",
        "feature_schema": feature_columns,
        "artifact_path": str(best_artifact),
        "candidate_artifacts": artifact_paths,
        "metrics": metrics_by_model,
        "random_seed": random_state,
        "split_strategy": "engine-level GroupShuffleSplit",
        "target": "RUL",
        "limitations": "Research baseline; requires independent engine/dataset validation and is not a maintenance guarantee.",
        "source_format": "C-MAPSS text directory or labeled CSV",
    }
    (destination / "maintenance_rul_feature_schema.json").write_text(json.dumps(feature_columns, indent=2), encoding="utf-8")
    (destination / "maintenance_rul_metrics.json").write_text(json.dumps(metrics_by_model, indent=2), encoding="utf-8")
    manifest["artifact_sha256"] = _sha256(best_artifact)
    from ml.common.registry.tracking import track_run

    manifest["experiment_tracking"] = track_run(
        "act-forensics-maintenance-rul",
        {"dataset_id": manifest["dataset_id"], "split_strategy": manifest["split_strategy"], "random_seed": random_state},
        metrics_by_model[best_name],
        [str(best_artifact)],
    )
    (destination / "run_manifest_rul.json").write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True, help="C-MAPSS directory or labeled CSV")
    parser.add_argument("--target", default="RUL")
    parser.add_argument("--output", default="artifacts/models/predictive_maintenance")
    args = parser.parse_args()
    print(json.dumps(train(args.data, args.target, args.output), indent=2))
