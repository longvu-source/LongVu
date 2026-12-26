"""Chọn ngưỡng nhị phân bằng Otsu, Adaptive hoặc giá trị cố định."""

import cv2
import numpy as np


def threshold_image(
    gray: np.ndarray,
    method: str = "Otsu",
    fixed_threshold: int = 127,
    adaptive_block_size: int = 11,
    adaptive_c: float = 2.0,
) -> tuple[np.ndarray, int | None]:
    if gray is None or gray.size == 0:
        raise ValueError("Ảnh xám rỗng.")
    if method not in {"Otsu", "Adaptive", "Fixed"}:
        raise ValueError("Phương pháp nhị phân hóa không hợp lệ.")

    if method == "Adaptive":
        if adaptive_block_size < 3 or adaptive_block_size % 2 == 0:
            raise ValueError("Adaptive block size phải là số lẻ >= 3.")
        binary = cv2.adaptiveThreshold(
            gray,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV,
            adaptive_block_size,
            adaptive_c,
        )
        return binary, None

    if method == "Fixed":
        if not 0 <= fixed_threshold <= 255:
            raise ValueError("Ngưỡng cố định phải nằm trong khoảng 0-255.")
        _, binary = cv2.threshold(
            gray, fixed_threshold, 255, cv2.THRESH_BINARY_INV
        )
        return binary, fixed_threshold

    chosen, binary = cv2.threshold(
        gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU
    )
    return binary, int(chosen)
