"""Các phương pháp làm mờ và loại nhiễu ảnh."""

import cv2
import numpy as np


def apply_gaussian(gray: np.ndarray, kernel_size: int = 5) -> np.ndarray:
    if gray is None or gray.size == 0:
        raise ValueError("Ảnh xám rỗng.")
    if kernel_size < 1 or kernel_size % 2 == 0:
        raise ValueError("Kernel Gaussian phải là số lẻ dương.")
    return cv2.GaussianBlur(gray, (kernel_size, kernel_size), 0)


def apply_median(gray: np.ndarray, kernel_size: int = 3) -> np.ndarray:
    if gray is None or gray.size == 0:
        raise ValueError("Ảnh xám rỗng.")
    if kernel_size < 1 or kernel_size % 2 == 0:
        raise ValueError("Kernel Median phải là số lẻ dương.")
    return cv2.medianBlur(gray, kernel_size)
