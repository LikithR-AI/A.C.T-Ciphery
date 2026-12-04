import pandas as pd


def numeric_features(frame: pd.DataFrame, target: str) -> tuple[pd.DataFrame, pd.Series]:
    if target not in frame:
        raise ValueError(f"Missing target column: {target}")
    y = frame[target]
    X = frame.drop(columns=[target]).apply(pd.to_numeric, errors="coerce")
    X = X.select_dtypes(include="number").fillna(0)
    if X.empty:
        raise ValueError("No numeric feature columns remain")
    return X, y
