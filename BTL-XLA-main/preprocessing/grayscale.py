"""Chuyển ảnh màu sang ảnh xám."""

import cv2
import numpy as np


def convert_to_grayscale(image: np.ndarray) -> np.ndarray:
    """Nhận ảnh BGR hoặc ảnh xám và trả về ảnh xám."""
    if image is None or image.size == 0:
        raise ValueError("Ảnh đầu vào rỗng.")
    if image.ndim == 2:
        return image.copy()
    if image.ndim != 3 or image.shape[2] not in (3, 4):
        raise ValueError("Ảnh phải có 1, 3 hoặc 4 kênh màu.")
    if image.shape[2] == 4:
        image = cv2.cvtColor(image, cv2.COLOR_BGRA2BGR)
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)