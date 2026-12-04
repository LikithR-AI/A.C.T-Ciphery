def normalize_binary_labels(values):
    """Normalize common binary encodings to 0/1 without hiding invalid labels."""
    import pandas as pd

    series = pd.Series(values)
    if series.isna().any():
        raise ValueError("Labels contain missing values")
    unique = set(series.tolist())
    if unique <= {0, 1}:
        return series.astype(int)
    if unique <= {-1, 1}:
        return series.map({-1: 0, 1: 1}).astype(int)
    if len(unique) == 2:
        mapping = {value: index for index, value in enumerate(sorted(unique, key=str))}
        return series.map(mapping).astype(int)
    raise ValueError(f"Expected a binary label column, found {len(unique)} classes")
