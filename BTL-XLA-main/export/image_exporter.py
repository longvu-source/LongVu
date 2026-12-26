"""Xuất ảnh mở rộng sang PNG/JPG/BMP."""

from pathlib import Path

import cv2
import numpy as np


def export_image(path: str | Path, image: np.ndarray) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    success, encoded = cv2.imencode(target.suffix.lower() or ".png", image)
    if not success:
        raise ValueError(f"Không xuất được ảnh dạng {target.suffix}.")
    encoded.tofile(target)
    return target
