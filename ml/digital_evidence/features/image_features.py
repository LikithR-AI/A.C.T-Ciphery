"""Explainable baseline features for image manipulation research."""
import io
from pathlib import Path

import numpy as np
from PIL import ExifTags, Image, ImageChops, ImageFilter


def extract_image_features(path: str | Path) -> dict[str, float]:
    path = Path(path)
    with Image.open(path) as image:
        image.load()
        rgb = image.convert("RGB")
        array = np.asarray(rgb, dtype=np.float32)
        buffer = io.BytesIO()
        rgb.save(buffer, format="JPEG", quality=90)
        buffer.seek(0)
        buffer.seek(0)
        with Image.open(buffer) as recompressed:
            diff = np.asarray(ImageChops.difference(rgb, recompressed), dtype=np.float32)
        gray = np.asarray(rgb.convert("L"), dtype=np.float32)
        spectrum = np.abs(np.fft.fftshift(np.fft.fft2(gray)))
        log_spectrum = np.log1p(spectrum)
        cy, cx = gray.shape[0] // 2, gray.shape[1] // 2
        radius = min(cx, cy)
        y_grid, x_grid = np.ogrid[: gray.shape[0], : gray.shape[1]]
        high_frequency = ((x_grid - cx) ** 2 + (y_grid - cy) ** 2) >= max(1, int(radius * 0.65)) ** 2
        blurred = np.asarray(rgb.convert("L").filter(ImageFilter.GaussianBlur(2)), dtype=np.float32)
        residual = gray - blurred
        exif = image.getexif()
        tags = {ExifTags.TAGS.get(k, str(k)): str(v) for k, v in exif.items()}
    features = {
        "width": float(rgb.width),
        "height": float(rgb.height),
        "mean_red": float(array[:, :, 0].mean()),
        "mean_green": float(array[:, :, 1].mean()),
        "mean_blue": float(array[:, :, 2].mean()),
        "ela_mean": float(diff.mean()),
        "ela_std": float(diff.std()),
        "frequency_mean": float(log_spectrum.mean()),
        "frequency_std": float(log_spectrum.std()),
        "high_frequency_energy": float(log_spectrum[high_frequency].mean()) if high_frequency.any() else 0.0,
        "noise_mean": float(residual.mean()),
        "noise_std": float(residual.std()),
        "noise_abs_mean": float(np.abs(residual).mean()),
        "exif_count": float(len(tags)),
        "has_camera_metadata": float(any(key in tags for key in ("Make", "Model", "DateTimeOriginal"))),
    }
    try:
        import cv2

        gray_uint8 = np.asarray(rgb.convert("L"), dtype=np.uint8)
        edges = cv2.Canny(gray_uint8, 100, 200)
        features.update({
            "edge_density": float(np.mean(edges > 0)),
            "laplacian_variance": float(cv2.Laplacian(gray_uint8, cv2.CV_64F).var()),
            "blur_indicator": float(cv2.Laplacian(gray_uint8, cv2.CV_64F).var()),
            "texture_std": float(cv2.Laplacian(gray_uint8, cv2.CV_64F).std()),
            "jpeg_blockiness": float(_jpeg_blockiness(gray_uint8)),
        })
    except ImportError:
        features.update({
            "edge_density": 0.0,
            "laplacian_variance": 0.0,
            "blur_indicator": 0.0,
            "texture_std": 0.0,
            "jpeg_blockiness": 0.0,
        })
    return features


def _jpeg_blockiness(gray_uint8: np.ndarray) -> float:
    """Estimate 8-pixel boundary discontinuities without assuming JPEG input."""
    array = gray_uint8.astype(np.float32)
    vertical_edges = np.arange(8, array.shape[1], 8)
    horizontal_edges = np.arange(8, array.shape[0], 8)
    vertical = (
        np.abs(array[:, vertical_edges] - array[:, vertical_edges - 1]).mean()
        if len(vertical_edges)
        else 0.0
    )
    horizontal = (
        np.abs(array[horizontal_edges, :] - array[horizontal_edges - 1, :]).mean()
        if len(horizontal_edges)
        else 0.0
    )
    return float((vertical + horizontal) / 2.0)
