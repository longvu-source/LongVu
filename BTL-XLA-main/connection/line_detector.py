"""Phát hiện đoạn thẳng bằng Canny và Hough."""

import cv2
import numpy as np


def detect_line_segments(
    binary: np.ndarray,
    min_line_ratio: float = 0.025,
) -> list[tuple[int, int, int, int]]:
    """Trả về các đoạn thẳng sau Canny; kết quả có thể chứa viền khối."""
    if binary is None or binary.size == 0:
        raise ValueError("Ảnh nhị phân rỗng.")
    height, width = binary.shape[:2]
    edges = cv2.Canny(binary, 40, 120)
    minimum = max(15, round(min(height, width) * min_line_ratio))
    segments = cv2.HoughLinesP(
        edges,
        1,
        np.pi / 180,
        threshold=max(12, minimum // 2),
        minLineLength=minimum,
        maxLineGap=max(8, minimum // 2),
    )
    if segments is None:
        return []
    return [tuple(map(int, segment)) for segment in np.asarray(segments).reshape(-1, 4)]
