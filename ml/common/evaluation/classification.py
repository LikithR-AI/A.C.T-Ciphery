"""Shared, leakage-aware classification candidate comparison."""
from __future__ import annotations

import json
import re
from pathlib import Path


def fit_classification_candidates(
    X,
    y,
    output_dir: str | Path,
    prefix: str,
    dataset_id: str,
    dataset_version: str,
    feature_names: list[str],
    module: str | None = None,
    random_state: int = 42,
    test_size: float = 0.2,
    groups=None,
    time_order=None,
    time_test_start=None,
    manifest_name: str = "run_manifest.json",
) -> dict:
    import joblib
    import xgboost as xgb
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import GroupShuffleSplit, train_test_split
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    from ml.common.evaluation.metrics import classification_metrics
    from ml.common.evaluation.plots import save_classification_plots
    from ml.common.registry.artifacts import write_run_manifest

    safe_feature_names = [re.sub(r"[^A-Za-z0-9_]", "_", str(name)) for name in feature_names]
    safe_feature_names = [name or f"feature_{index}" for index, name in enumerate(safe_feature_names)]
    X = X.copy()
    X.columns = safe_feature_names

    if time_order is not None:
        import numpy as np

        order = np.argsort(np.asarray(time_order))
        if time_test_start is not None:
            timestamps = np.asarray(time_order)
            test_mask = timestamps >= time_test_start
            train_idx, test_idx = order[~test_mask[order]], order[test_mask[order]]
        else:
            cut = max(1, min(len(order) - 1, int(len(order) * (1 - test_size))))
            train_idx, test_idx = order[:cut], order[cut:]
        if len(train_idx) == 0 or len(test_idx) == 0:
            raise ValueError("Chronological split produced an empty train or test partition")
        x_train, x_test = X.iloc[train_idx], X.iloc[test_idx]
        y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
        split_strategy = "chronological holdout"
    elif groups is not None:
        splitter = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=random_state)
        train_idx, test_idx = next(splitter.split(X, y, groups))
        x_train, x_test = X.iloc[train_idx], X.iloc[test_idx]
        y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
        split_strategy = "group-aware"
    else:
        x_train, x_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, stratify=y, random_state=random_state
        )
        split_strategy = "stratified random"

    models = {
        "random_forest": RandomForestClassifier(
            n_estimators=250,
            class_weight="balanced",
            random_state=random_state,
            n_jobs=2,
        ),
        "xgboost": xgb.XGBClassifier(
            n_estimators=250,
            max_depth=5,
            learning_rate=0.05,
            subsample=0.85,
            colsample_bytree=0.85,
            eval_metric="logloss",
            tree_method="hist",
            n_jobs=2,
            random_state=random_state,
        ),
        "logistic_regression": make_pipeline(
            StandardScaler(),
            LogisticRegression(
                class_weight="balanced",
                max_iter=2000,
                random_state=random_state,
            ),
        ),
    }
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    metrics_destination = Path("artifacts/metrics")
    explainability_destination = Path("artifacts/explainability") / prefix
    metrics_destination.mkdir(parents=True, exist_ok=True)
    explainability_destination.mkdir(parents=True, exist_ok=True)
    metrics_by_model = {}
    artifact_paths = {}
    plot_paths = {}
    for name, model in models.items():
        model.fit(x_train, y_train)
        predicted = model.predict(x_test)
        scores = model.predict_proba(x_test)[:, 1]
        metrics = classification_metrics(y_test, predicted, scores)
        metrics["model"] = name
        metrics["train_rows"] = int(len(x_train))
        metrics["test_rows"] = int(len(x_test))
        metrics_by_model[name] = metrics
        artifact = destination / f"{prefix}_{name}.joblib"
        joblib.dump(model, artifact)
        artifact_paths[name] = str(artifact)
        plot_paths[name] = save_classification_plots(y_test, predicted, scores, destination / "plots", f"{prefix}_{name}")
        importance = getattr(model, "feature_importances_", None)
        if importance is None and hasattr(model, "named_steps"):
            estimator = next(
                (step for step in model.named_steps.values() if hasattr(step, "coef_")),
                None,
            )
            if estimator is not None:
                importance = abs(estimator.coef_[0])
        if importance is not None:
            ranked = sorted(zip(feature_names, importance, strict=True), key=lambda pair: pair[1], reverse=True)
            importance_report = json.dumps(
                [{"feature": feature, "importance": float(value)} for feature, value in ranked], indent=2
            )
            (destination / f"{prefix}_{name}_feature_importance.json").write_text(importance_report, encoding="utf-8")
            (explainability_destination / f"{name}_feature_importance.json").write_text(importance_report, encoding="utf-8")

    best_name = max(metrics_by_model, key=lambda name: (metrics_by_model[name].get("pr_auc", 0), metrics_by_model[name]["f1"]))
    best_artifact = destination / f"{prefix}_best.joblib"
    import shutil

    shutil.copy2(artifact_paths[best_name], best_artifact)
    (destination / f"{prefix}_feature_schema.json").write_text(json.dumps(feature_names, indent=2), encoding="utf-8")
    (destination / f"{prefix}_metrics.json").write_text(json.dumps(metrics_by_model, indent=2), encoding="utf-8")
    (metrics_destination / f"{prefix}.json").write_text(json.dumps(metrics_by_model, indent=2), encoding="utf-8")
    manifest = {
        "model_id": f"{prefix}_best",
        "module": module or prefix,
        "task": prefix,
        "algorithm": best_name,
        "dataset_id": dataset_id,
        "dataset_version": dataset_version,
        "feature_schema": feature_names,
        "artifact_path": str(best_artifact),
        "candidate_artifacts": artifact_paths,
        "metrics": metrics_by_model,
        "plots": plot_paths,
        "random_seed": random_state,
        "split_strategy": split_strategy,
        "limitations": "Research baseline; not proof or a calibrated probability without further validation.",
    }
    from ml.common.registry.tracking import track_run

    manifest["experiment_tracking"] = track_run(
        f"act-forensics-{prefix}",
        {"dataset_id": dataset_id, "dataset_version": dataset_version, "split_strategy": split_strategy, "random_seed": random_state},
        metrics_by_model[best_name],
        [str(best_artifact)],
    )
    write_run_manifest(destination, manifest, filename=manifest_name)
    return manifest
