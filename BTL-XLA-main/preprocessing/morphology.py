"""Làm sạch ảnh nhị phân bằng Opening và Closing."""

import cv2
import numpy as np


def apply_morphology(
    binary: np.ndarray,
    opening_kernel_size: int = 3,
    closing_kernel_size: int = 3,
) -> np.ndarray:
    if binary is None or binary.size == 0:
        raise ValueError("Ảnh nhị phân rỗng.")
    if opening_kernel_size < 1 or closing_kernel_size < 1:
        raise ValueError("Kích thước kernel morphology phải dương.")
    opening_kernel = cv2.getStructuringElement(
        cv2.MORPH_ELLIPSE,
        (opening_kernel_size, opening_kernel_size),
    )
    closing_kernel = cv2.getStructuringElement(
        cv2.MORPH_ELLIPSE,
        (closing_kernel_size, closing_kernel_size),
    )
    opened = cv2.morphologyEx(binary, cv2.MORPH_OPEN, opening_kernel)
    return cv2.morphologyEx(opened, cv2.MORPH_CLOSE, closing_kernel)
