"""Small, file-based evaluation plots for reproducible experiment reports."""
from pathlib import Path


def save_classification_plots(y_true, y_pred, y_score, output_dir: str | Path, prefix: str) -> list[str]:
    import matplotlib.pyplot as plt
    from sklearn.metrics import ConfusionMatrixDisplay, PrecisionRecallDisplay, RocCurveDisplay

    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    paths = []

    figure, axis = plt.subplots(figsize=(5, 4))
    ConfusionMatrixDisplay.from_predictions(y_true, y_pred, ax=axis, colorbar=False)
    figure.tight_layout()
    path = destination / f"{prefix}_confusion_matrix.png"
    figure.savefig(path, dpi=140)
    plt.close(figure)
    paths.append(str(path))

    if y_score is not None and len(set(y_true)) > 1:
        figure, axis = plt.subplots(figsize=(5, 4))
        RocCurveDisplay.from_predictions(y_true, y_score, ax=axis)
        figure.tight_layout()
        path = destination / f"{prefix}_roc_curve.png"
        figure.savefig(path, dpi=140)
        plt.close(figure)
        paths.append(str(path))

        figure, axis = plt.subplots(figsize=(5, 4))
        PrecisionRecallDisplay.from_predictions(y_true, y_score, ax=axis)
        figure.tight_layout()
        path = destination / f"{prefix}_precision_recall_curve.png"
        figure.savefig(path, dpi=140)
        plt.close(figure)
        paths.append(str(path))
    return paths
