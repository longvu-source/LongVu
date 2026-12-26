"""Lọc nhiễu Gaussian."""

import cv2
import numpy as np


def gaussian_blur(gray: np.ndarray, kernel_size: int = 5) -> np.ndarray:
    """Làm trơn ảnh xám; kernel luôn là số lẻ dương."""
    if gray is None or gray.size == 0:
        raise ValueError("Ảnh xám đầu vào rỗng.")
    if kernel_size < 1:
        raise ValueError("Kích thước kernel phải lớn hơn 0.")
    if kernel_size % 2 == 0:
        kernel_size += 1
    return cv2.GaussianBlur(gray, (kernel_size, kernel_size), 0)