"""Ước lượng đầu mũi tên bằng mô hình tam giác tại đầu đoạn."""

import cv2
import numpy as np


def detect_arrow_tip(
    binary: np.ndarray,
    source: tuple[int, int],
    target: tuple[int, int],
) -> bool:
    """Kiểm tra vùng gần đầu đích có hình tam giác hoặc đầu mũi tên đủ rõ."""
    if binary is None or binary.size == 0:
        return False
    tx, ty = target
    sx, sy = source
    dx, dy = tx - sx, ty - sy
    distance = float(np.hypot(dx, dy))
    if distance < 4:
        return False
    ux, uy = dx / distance, dy / distance
    px, py = -uy, ux
    radius = max(5, round(min(binary.shape[:2]) * 0.012))
    points = []
    for factor in (0.0, 0.7, 1.0):
        cx = tx - ux * radius * factor
        cy = ty - uy * radius * factor
        points.append((int(round(cx + px * radius * 0.55)),
                       int(round(cy + py * radius * 0.55))))
        points.append((int(round(cx - px * radius * 0.55)),
                       int(round(cy - py * radius * 0.55))))
    xs = [point[0] for point in points]
    ys = [point[1] for point in points]
    x1, x2 = max(0, min(xs)), min(binary.shape[1] - 1, max(xs))
    y1, y2 = max(0, min(ys)), min(binary.shape[0] - 1, max(ys))
    if x2 <= x1 or y2 <= y1:
        return False
    roi = binary[y1:y2 + 1, x1:x2 + 1]
    return cv2.countNonZero(roi) / float(max(1, roi.size)) >= 0.12
