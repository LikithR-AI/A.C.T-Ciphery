"""Resource-conscious, source-aware PyTorch CNN experiment for image labels."""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path


def train(
    csv_path: str,
    output_dir: str,
    epochs: int = 20,
    image_size: int = 224,
    batch_size: int = 16,
    patience: int = 4,
    seed: int = 42,
) -> dict:
    try:
        import numpy as np
        import torch
        from PIL import Image
        from torch import nn
        from torch.utils.data import DataLoader, Dataset, Subset
        from torchvision import transforms
    except ImportError as exc:
        raise RuntimeError("Install the optional PyTorch stack before running the CNN experiment.") from exc

    import pandas as pd
    from sklearn.metrics import confusion_matrix, precision_recall_fscore_support, roc_auc_score

    from ml.digital_evidence.models.cnn import build_model

    frame = pd.read_csv(csv_path)
    if not {"path", "label"} <= set(frame.columns):
        raise ValueError("CNN image manifest requires path and label columns")
    if frame["path"].duplicated().any():
        raise ValueError("CNN manifest contains duplicate image paths")
    group_column = next((name for name in ("group", "source_id") if name in frame), None)
    if group_column is None:
        frame["_group"] = frame["path"].map(lambda value: Path(value).stem.split("_")[0])
        group_column = "_group"
    groups = frame[group_column].astype(str)
    if groups.nunique() < 2:
        raise ValueError("CNN source-aware split requires at least two groups")

    from sklearn.model_selection import GroupShuffleSplit

    splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=seed)
    train_idx, validation_idx = next(splitter.split(frame, frame["label"], groups))

    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)

    class ImageDataset(Dataset):
        def __init__(self, rows):
            self.rows = rows.reset_index(drop=True)
            self.transform = transforms.Compose([
                transforms.Resize((image_size, image_size)),
                transforms.ToTensor(),
                transforms.Normalize((0.5, 0.5, 0.5), (0.5, 0.5, 0.5)),
            ])

        def __len__(self):
            return len(self.rows)

        def __getitem__(self, index):
            row = self.rows.iloc[index]
            with Image.open(row["path"]).convert("RGB") as image:
                return self.transform(image), int(row["label"])

    dataset = ImageDataset(frame)
    train_data = Subset(dataset, train_idx.tolist())
    validation_data = Subset(dataset, validation_idx.tolist())
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = build_model().to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    train_labels = frame.iloc[train_idx]["label"].astype(int).to_numpy()
    class_counts = np.bincount(train_labels, minlength=2).astype(np.float32)
    class_weights = class_counts.sum() / np.maximum(class_counts, 1.0)
    class_weights /= class_weights.mean()
    criterion = nn.CrossEntropyLoss(weight=torch.tensor(class_weights, dtype=torch.float32, device=device))
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    train_loader = DataLoader(train_data, batch_size=batch_size, shuffle=True, num_workers=0)
    validation_loader = DataLoader(validation_data, batch_size=batch_size, num_workers=0)
    best_loss = float("inf")
    stale = 0
    history = []
    best_metrics = {}
    best_epoch_metrics = {}
    for epoch in range(epochs):
        model.train()
        train_loss = 0.0
        for images, labels in train_loader:
            images, labels = images.to(device), labels.to(device)
            optimizer.zero_grad()
            loss = criterion(model(images), labels)
            loss.backward()
            optimizer.step()
            train_loss += float(loss.item()) * len(labels)
        model.eval()
        validation_loss = 0.0
        truth, predicted, scores = [], [], []
        with torch.no_grad():
            for images, labels in validation_loader:
                logits = model(images.to(device))
                validation_loss += float(criterion(logits, labels.to(device)).item()) * len(labels)
                probabilities = torch.softmax(logits, dim=1)[:, 1].cpu().numpy()
                truth.extend(labels.numpy().tolist())
                predicted.extend((probabilities >= 0.5).astype(int).tolist())
                scores.extend(probabilities.tolist())
        validation_loss /= max(1, len(validation_data))
        precision, recall, f1, _ = precision_recall_fscore_support(truth, predicted, average="binary", zero_division=0)
        best_metrics = {
            "accuracy": float(np.mean(np.asarray(truth) == np.asarray(predicted))),
            "precision": float(precision),
            "recall": float(recall),
            "f1": float(f1),
            "confusion_matrix": confusion_matrix(truth, predicted, labels=[0, 1]).tolist(),
            "roc_auc": float(roc_auc_score(truth, scores)) if len(set(truth)) > 1 else None,
        }
        history.append({"epoch": epoch + 1, "train_loss": train_loss / max(1, len(train_data)), "validation_loss": validation_loss, **best_metrics})
        if validation_loss < best_loss:
            best_loss, stale = validation_loss, 0
            best_epoch_metrics = dict(best_metrics)
            torch.save({"state_dict": model.state_dict(), "image_size": image_size, "seed": seed}, destination / "digital_evidence_cnn.pt")
        else:
            stale += 1
            if stale >= patience:
                break
    report = {
        "device": str(device),
        "epochs_completed": len(history),
        "best_validation_loss": best_loss,
        "metrics": best_epoch_metrics,
        "class_weights": class_weights.tolist(),
        "history": history,
        "split_strategy": "GroupShuffleSplit by manifest group/source_id or filename prefix fallback",
        "train_groups": int(groups.iloc[train_idx].nunique()),
        "validation_groups": int(groups.iloc[validation_idx].nunique()),
    }
    (destination / "cnn_training_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True)
    parser.add_argument("--output", default="artifacts/models/digital_evidence")
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--image-size", type=int, default=224)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--patience", type=int, default=4)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    print(json.dumps(train(args.data, args.output, args.epochs, args.image_size, args.batch_size, args.patience, args.seed), indent=2))
