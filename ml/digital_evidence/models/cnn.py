"""Optional PyTorch CNN research scaffold, kept separate from the baseline."""


def build_model(num_classes: int = 2):
    try:
        import torch.nn as nn
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise RuntimeError("Install requirements-ml.txt to use the CNN scaffold") from exc

    return nn.Sequential(
        nn.Conv2d(3, 32, kernel_size=3, padding=1),
        nn.ReLU(),
        nn.MaxPool2d(2),
        nn.Conv2d(32, 64, kernel_size=3, padding=1),
        nn.ReLU(),
        nn.AdaptiveAvgPool2d((1, 1)),
        nn.Flatten(),
        nn.Linear(64, num_classes),
    )
