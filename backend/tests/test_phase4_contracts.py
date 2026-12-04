from pathlib import Path

import pandas as pd

from ml.digital_evidence.features.image_features import extract_image_features
from ml.predictive_maintenance.data.cmapss import load_cmapss, make_rul_windows
from ml.predictive_maintenance.data.metropt import make_feature_windows


def test_image_feature_contract_is_numeric():
    path = next(Path("static/uploads").glob("*.jpeg"))
    features = extract_image_features(path)
    assert len(features) >= 15
    assert all(isinstance(value, float) for value in features.values())
    assert "edge_density" in features
    assert "noise_std" in features


def test_cmapss_csv_loader_and_windows(tmp_path):
    rows = []
    for unit in ("A", "B"):
        for cycle in range(1, 5):
            rows.append({"unit_id": unit, "cycle": cycle, "sensor_1": cycle, "sensor_2": 2 * cycle, "RUL": 4 - cycle})
    source = tmp_path / "rul.csv"
    pd.DataFrame(rows).to_csv(source, index=False)
    frame = load_cmapss(source)
    windows, targets = make_rul_windows(frame, ["sensor_1", "sensor_2"], sequence_length=2)
    assert windows.shape == (6, 2, 2)
    assert targets.tolist() == [2.0, 1.0, 0.0, 2.0, 1.0, 0.0]


def test_metropt_windows_use_publisher_failure_intervals(tmp_path):
    source = tmp_path / "metropt.csv"
    pd.DataFrame(
        [
            {"timestamp": "2020-04-17 23:55:00", "TP2": 1.0, "TP3": 2.0},
            {"timestamp": "2020-04-18 00:00:00", "TP2": 1.0, "TP3": 2.0},
            {"timestamp": "2020-04-18 00:05:00", "TP2": 3.0, "TP3": 4.0},
        ]
    ).to_csv(source, index=False)
    features, labels, timestamps = make_feature_windows(source)
    assert len(features) == 3
    assert labels.tolist() == [0, 1, 1]
    assert timestamps.is_monotonic_increasing
    assert "TP2__mean" in features.columns
