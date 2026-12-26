"""Xác định góc nghiêng và chỉnh lại ảnh tiền xử lý."""

import cv2
import numpy as np


def estimate_deskew_angle(binary: np.ndarray) -> float:
    """Ước lượng góc bằng Hough của các đoạn nằm ngang/dọc.

    Chỉ xem ảnh có nghiêng nhẹ (<=45°); góc ngoài phạm vi được trả về 0.
    """
    if binary is None or binary.size == 0:
        raise ValueError("Ảnh nhị phân rỗng.")
    edges = cv2.Canny(binary, 50, 150)
    lines = cv2.HoughLines(edges, 1, np.pi / 1800, threshold=max(100, min(edges.shape) // 3))
    if lines is None:
        return 0.0
    angles = []
    for rho_theta in lines[:, 0, :]:
        angle = float(rho_theta[1] * 180.0 / np.pi)
        angle = (angle + 90.0) % 180.0 - 90.0
        if -45.0 <= angle <= 45.0:
            angles.append(angle)
    if not angles:
        return 0.0
    median = float(np.median(angles))
    return median if abs(median) > 0.5 else 0.0


def deskew_image(image: np.ndarray, angle: float) -> np.ndarray:
    """Xoay quanh tâm, lấp nền trắng và giữ kích thước ảnh gốc."""
    if image is None or image.size == 0:
        raise ValueError("Ảnh đầu vào rỗng.")
    if abs(angle) < 0.01:
        return image.copy()
    height, width = image.shape[:2]
    center = (width // 2, height // 2)
    matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
    cos = abs(matrix[0, 0])
    sin = abs(matrix[0, 1])
    new_width = round(height * sin + width * cos)
    new_height = round(height * cos + width * sin)
    matrix[0, 2] += new_width / 2 - center[0]
    matrix[1, 2] += new_height / 2 - center[1]
    background = 255 if image.ndim == 2 else (255, 255, 255)
    return cv2.warpAffine(
        image,
        matrix,
        (new_width, new_height),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=background,
    )
