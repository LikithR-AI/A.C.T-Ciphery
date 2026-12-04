"""Train an engine-grouped PyTorch LSTM RUL baseline on NASA C-MAPSS."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def train(
    data_path: str,
    output_dir: str = "artifacts/models/predictive_maintenance",
    sequence_length: int = 30,
    epochs: int = 5,
    batch_size: int = 256,
    max_windows_per_unit: int = 800,
    seed: int = 42,
) -> dict:
    import numpy as np
    import torch
    from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
    from sklearn.model_selection import GroupShuffleSplit
    from sklearn.preprocessing import StandardScaler
    from torch.utils.data import DataLoader, TensorDataset

    from ml.predictive_maintenance.data.cmapss import load_cmapss, select_sensor_features
    from ml.predictive_maintenance.models.lstm import build_rul_lstm
    from ml.predictive_maintenance.training.train_rul import _nasa_score

    torch.manual_seed(seed)
    np.random.seed(seed)
    frame = load_cmapss(data_path)
    features = select_sensor_features(frame)
    groups = frame["unit_id"].astype(str)
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=seed)
    train_idx, test_idx = next(splitter.split(frame, frame["RUL"], groups))
    train_units = set(groups.iloc[train_idx])
    test_units = set(groups.iloc[test_idx])
    scaler = StandardScaler().fit(frame.iloc[train_idx][features].astype(float))
    normalized = frame.copy()
    normalized[features] = scaler.transform(frame[features].astype(float))

    def windows_for_units(unit_names: set[str]):
        windows, targets = [], []
        for _, unit in normalized[normalized["unit_id"].isin(unit_names)].sort_values(["unit_id", "cycle"]).groupby("unit_id", sort=False):
            values = unit[features].to_numpy(dtype=np.float32)
            rul = unit["RUL"].to_numpy(dtype=np.float32)
            end_positions = np.arange(sequence_length, len(unit) + 1)
            if len(end_positions) > max_windows_per_unit:
                end_positions = np.linspace(end_positions[0], end_positions[-1], max_windows_per_unit, dtype=int)
            for end in end_positions:
                windows.append(values[end - sequence_length : end])
                targets.append(rul[end - 1])
        if not windows:
            raise ValueError("No complete LSTM RUL windows were produced")
        return np.asarray(windows, dtype=np.float32), np.asarray(targets, dtype=np.float32)

    x_train, y_train = windows_for_units(train_units)
    x_test, y_test = windows_for_units(test_units)
    train_loader = DataLoader(TensorDataset(torch.from_numpy(x_train), torch.from_numpy(y_train)), batch_size=batch_size, shuffle=True)
    test_loader = DataLoader(TensorDataset(torch.from_numpy(x_test), torch.from_numpy(y_test)), batch_size=batch_size)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = build_rul_lstm(len(features)).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    loss_fn = torch.nn.MSELoss()
    best_loss = float("inf")
    history = []
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    artifact = destination / "maintenance_rul_lstm.pt"
    for epoch in range(epochs):
        model.train()
        total = 0.0
        for values, targets in train_loader:
            values, targets = values.to(device), targets.to(device)
            optimizer.zero_grad()
            loss = loss_fn(model(values).squeeze(1), targets)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            total += float(loss.item()) * len(targets)
        model.eval()
        predictions = []
        truth = []
        with torch.no_grad():
            for values, targets in test_loader:
                predictions.extend(model(values.to(device)).squeeze(1).cpu().numpy().tolist())
                truth.extend(targets.numpy().tolist())
        val_loss = float(mean_squared_error(truth, predictions))
        history.append({"epoch": epoch + 1, "train_loss": total / len(x_train), "validation_loss": val_loss})
        if val_loss < best_loss:
            best_loss = val_loss
            torch.save({"state_dict": model.state_dict(), "features": features, "sequence_length": sequence_length, "scaler_mean": scaler.mean_.tolist(), "scaler_scale": scaler.scale_.tolist(), "seed": seed}, artifact)

    predictions = np.asarray(predictions)
    truth = np.asarray(truth)
    metrics = {
        "mae": float(mean_absolute_error(truth, predictions)),
        "rmse": float(mean_squared_error(truth, predictions) ** 0.5),
        "r2": float(r2_score(truth, predictions)),
        "nasa_score": _nasa_score(truth, predictions),
        "model": "lstm",
        "train_windows": int(len(x_train)),
        "test_windows": int(len(x_test)),
        "train_units": len(train_units),
        "test_units": len(test_units),
    }
    report = {
        "model_id": "maintenance_rul_lstm",
        "module": "predictive_maintenance",
        "task": "remaining_useful_life",
        "algorithm": "lstm",
        "dataset_id": "nasa-cmapss",
        "dataset_version": "published",
        "artifact_path": str(artifact),
        "feature_schema": features,
        "metrics": metrics,
        "history": history,
        "device": str(device),
        "sequence_length": sequence_length,
        "split_strategy": "engine-level GroupShuffleSplit",
        "registerable": False,
        "registration_note": "PyTorch sequence checkpoint; use the LSTM-specific runtime path rather than tabular joblib inference.",
        "limitations": "Research baseline; PyTorch checkpoint requires the matching model/runtime and independent validation.",
    }
    (destination / "run_manifest_lstm.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True)
    parser.add_argument("--output", default="artifacts/models/predictive_maintenance")
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--sequence-length", type=int, default=30)
    parser.add_argument("--batch-size", type=int, default=256)
    args = parser.parse_args()
    print(json.dumps(train(args.data, args.output, args.sequence_length, args.epochs, args.batch_size), indent=2))
