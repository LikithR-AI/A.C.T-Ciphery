"""Load and prepare NASA C-MAPSS-style run-to-failure data.

The loader accepts either a directory containing the conventional
``train_FD00*.txt``/``test_FD00*.txt``/``RUL_FD00*.txt`` files or a CSV that
already contains a numeric RUL target.  It never downloads data and keeps the
engine/unit identifier available for leakage-safe splitting.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

CMAPSS_COLUMNS = [
    "unit_id",
    "cycle",
    "setting_1",
    "setting_2",
    "setting_3",
    *[f"sensor_{index}" for index in range(1, 22)],
]


def _read_txt(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(path, sep=r"\s+", header=None, engine="python")
    if frame.shape[1] > len(CMAPSS_COLUMNS):
        frame = frame.iloc[:, : len(CMAPSS_COLUMNS)]
    frame.columns = CMAPSS_COLUMNS[: frame.shape[1]]
    return frame


def _training_frame(path: Path) -> pd.DataFrame:
    files = sorted(path.glob("train_FD*.txt"))
    if not files:
        raise FileNotFoundError(f"No C-MAPSS train_FD*.txt files found under {path}")
    frames = []
    for train_file in files:
        frame = _read_txt(train_file)
        frame["source_file"] = train_file.name
        frames.append(frame)
    data = pd.concat(frames, ignore_index=True)
    data["unit_id"] = data["source_file"].str.replace("train_", "", regex=False).str.replace(".txt", "", regex=False) + "_" + data["unit_id"].astype(str)
    max_cycle = data.groupby("unit_id")["cycle"].transform("max")
    data["RUL"] = (max_cycle - data["cycle"]).astype(float)
    return data


def load_cmapss(path: str | Path, target: str = "RUL") -> pd.DataFrame:
    """Return a normalized frame with ``unit_id``, ``cycle`` and ``RUL``."""
    source = Path(path)
    if source.is_file():
        frame = pd.read_csv(source)
        if target not in frame.columns:
            raise ValueError(f"CSV must contain a '{target}' target column")
        if "unit_id" not in frame.columns:
            frame["unit_id"] = "single_unit"
        if "cycle" not in frame.columns:
            frame["cycle"] = range(1, len(frame) + 1)
        frame[target] = pd.to_numeric(frame[target], errors="raise")
        return frame.rename(columns={target: "RUL"})
    if not source.is_dir():
        raise FileNotFoundError(f"C-MAPSS source does not exist: {source}")
    return _training_frame(source)


def select_sensor_features(frame: pd.DataFrame, target: str = "RUL") -> list[str]:
    """Select numeric, non-identifier features and remove constant columns."""
    excluded = {target, "unit_id", "cycle", "source_file"}
    candidates = [
        column
        for column in frame.select_dtypes(include="number").columns
        if column not in excluded
    ]
    return [column for column in candidates if frame[column].nunique(dropna=False) > 1]


def make_rul_windows(
    frame: pd.DataFrame,
    feature_columns: list[str],
    sequence_length: int = 30,
) -> tuple["object", "object"]:
    """Create chronological fixed-length windows for an optional LSTM run."""
    import numpy as np

    if sequence_length < 2:
        raise ValueError("sequence_length must be at least 2")
    windows, targets = [], []
    for _, unit in frame.sort_values(["unit_id", "cycle"]).groupby("unit_id", sort=False):
        values = unit[feature_columns].to_numpy(dtype=np.float32)
        rul = unit["RUL"].to_numpy(dtype=np.float32)
        for end in range(sequence_length, len(unit) + 1):
            windows.append(values[end - sequence_length : end])
            targets.append(rul[end - 1])
    if not windows:
        raise ValueError("No complete RUL windows can be formed from the supplied data")
    return np.asarray(windows, dtype=np.float32), np.asarray(targets, dtype=np.float32)
