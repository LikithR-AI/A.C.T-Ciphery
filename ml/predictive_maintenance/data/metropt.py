"""MetroPT-3 feature windows and labels derived from UCI failure reports."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

FAILURE_INTERVALS = (
    ("2020-04-18 00:00:00", "2020-04-18 23:59:59"),
    ("2020-05-29 23:30:00", "2020-05-30 06:00:00"),
    ("2020-06-05 10:00:00", "2020-06-07 14:30:00"),
    ("2020-07-15 14:30:00", "2020-07-15 19:00:00"),
)


def _failure_mask(index: pd.DatetimeIndex) -> pd.Series:
    mask = pd.Series(False, index=index)
    for start, end in FAILURE_INTERVALS:
        mask |= (index >= pd.Timestamp(start)) & (index <= pd.Timestamp(end))
    return mask


def make_feature_windows(csv_path: str | Path, window: str = "5min") -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    """Aggregate raw 10-second readings into time windows without shuffling."""
    frame = pd.read_csv(csv_path)
    timestamp_column = "timestamp"
    if timestamp_column not in frame:
        raise ValueError("MetroPT-3 data must contain a timestamp column")
    timestamps = pd.to_datetime(frame.pop(timestamp_column), errors="raise")
    frame = frame.drop(columns=[column for column in frame.columns if column.lower().startswith("unnamed")], errors="ignore")
    numeric = frame.apply(pd.to_numeric, errors="coerce")
    numeric = numeric.dropna(axis=1, how="all").fillna(0)
    numeric.index = timestamps
    grouped = numeric.resample(window)
    means = grouped.mean().add_suffix("__mean")
    stds = grouped.std().fillna(0).add_suffix("__std")
    minimums = grouped.min().add_suffix("__min")
    maximums = grouped.max().add_suffix("__max")
    features = pd.concat([means, stds, minimums, maximums], axis=1).replace([float("inf"), float("-inf")], 0).fillna(0)
    labels = _failure_mask(features.index).astype(int)
    return features.reset_index(drop=True), labels.reset_index(drop=True), pd.Series(features.index)


def failure_interval_metadata() -> list[dict[str, str]]:
    return [{"start": start, "end": end} for start, end in FAILURE_INTERVALS]
