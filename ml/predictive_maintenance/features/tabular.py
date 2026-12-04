from __future__ import annotations

import pandas as pd


def numeric_features(frame: pd.DataFrame, target: str, exclude: tuple[str, ...] = ()) -> tuple[pd.DataFrame, pd.Series]:
    if target not in frame:
        raise ValueError(f"Missing target column: {target}")
    y = frame[target]
    X = frame.drop(columns=[target, *[c for c in exclude if c in frame]], errors="ignore")
    X = X.select_dtypes(include="number").replace([float("inf"), float("-inf")], pd.NA).fillna(0)
    if X.empty:
        raise ValueError("No numeric feature columns remain")
    return X, y


def write_inspection_report(frame: pd.DataFrame, target: str, output_path: str) -> None:
    import json

    report = {
        "rows": int(len(frame)),
        "columns": list(frame.columns),
        "missing_values": frame.isna().sum().to_dict(),
        "target_counts": frame[target].value_counts(dropna=False).to_dict(),
        "numeric_summary": frame.select_dtypes(include="number").describe().to_dict(),
    }
    from pathlib import Path

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    Path(output_path).write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
