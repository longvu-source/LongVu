"""Nhị phân hóa và làm sạch ảnh nhị phân."""

import cv2
import numpy as np


def make_binary(blurred: np.ndarray) -> np.ndarray:
    """Otsu threshold ảnh nền sáng thành ảnh có nét vẽ màu trắng."""
    if blurred is None or blurred.size == 0:
        raise ValueError("Ảnh đã làm mờ đầu vào rỗng.")
    _, binary = cv2.threshold(
        blurred, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU
    )
    return binary


def clean_binary(binary: np.ndarray) -> np.ndarray:
    """Loại nhiễu nhỏ và nối các nét đứt nhẹ bằng phép hình thái."""
    if binary is None or binary.size == 0:
        raise ValueError("Ảnh nhị phân đầu vào rỗng.")
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    opened = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
    return cv2.morphologyEx(opened, cv2.MORPH_CLOSE, kernel)