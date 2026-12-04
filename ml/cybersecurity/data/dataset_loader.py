"""Load UCI CSV/ARFF data without visiting any URLs."""
from pathlib import Path


def load_tabular(path: str | Path):
    import pandas as pd

    source = Path(path)
    if source.suffix.lower() == ".arff":
        from scipy.io import arff

        data, _ = arff.loadarff(source)
        frame = pd.DataFrame(data)
        for column in frame.select_dtypes(include=["object"]).columns:
            frame[column] = frame[column].map(lambda value: value.decode() if isinstance(value, bytes) else value)
        return frame
    return pd.read_csv(source)
