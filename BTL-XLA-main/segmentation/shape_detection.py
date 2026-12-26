"""Phân loại đường bao thành các hình cơ bản trong sơ đồ khối."""

import cv2
import numpy as np


def classify_shape(contour: np.ndarray) -> str:
    """Phân loại hình chữ nhật, elip, hình thoi và hình bình hành."""
    perimeter = cv2.arcLength(contour, True)
    if perimeter <= 0:
        return "Không xác định"
    polygon = cv2.approxPolyDP(contour, 0.025 * perimeter, True)
    vertices = len(polygon)
    _, _, width, height = cv2.boundingRect(contour)
    aspect = width / max(height, 1)
    area = cv2.contourArea(contour)
    circularity = 4 * np.pi * area / (perimeter * perimeter)

    if vertices >= 6 and 0.55 <= aspect <= 1.8 and circularity >= 0.58:
        if 0.82 <= aspect <= 1.22 and circularity >= 0.78:
            return "Connector"
        return "Bắt đầu/Kết thúc"
    if vertices == 4:
        points = polygon.reshape(-1, 2).astype(float)
        edge_vectors = []
        for index in range(4):
            edge_vectors.append(
                points[(index + 1) % 4] - points[index]
            )

        horizontal_edges = 0
        slanted_vertical_edges = 0
        for edge in edge_vectors:
            edge_x, edge_y = abs(float(edge[0])), abs(float(edge[1]))
            edge_length = np.hypot(edge_x, edge_y)
            if edge_length <= 0:
                continue
            if edge_y / edge_length < 0.15:
                horizontal_edges += 1
            elif edge_x / edge_length >= 0.10:
                slanted_vertical_edges += 1

        if (
            aspect >= 1.15
            and horizontal_edges >= 2
            and slanted_vertical_edges >= 2
        ):
            return "Đầu vào/Đầu ra"

        interior_angles = []
        for index in range(4):
            current = points[index]
            previous = points[(index - 1) % 4] - current
            following = points[(index + 1) % 4] - current
            cosine = np.dot(previous, following) / (
                np.linalg.norm(previous) * np.linalg.norm(following)
            )
            interior_angles.append(np.arccos(np.clip(cosine, -1.0, 1.0)))
        right_angle_error = max(
            abs(angle - np.pi / 2) for angle in interior_angles
        )
        return "Quy trình" if right_angle_error < 0.2 else "Quyết định"
    if vertices >= 5 and 0.4 <= aspect <= 2.5:
        return "Bắt đầu/Kết thúc"
    return "Không xác định"