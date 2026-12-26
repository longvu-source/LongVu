"""Phát hiện thành phần sơ đồ và quan hệ nối cơ bản."""

from dataclasses import asdict, dataclass
from typing import Any

import cv2
import numpy as np

from connection.arrow_detector import detect_arrow_tip
from connection.connection_builder import build_connection
from connection.line_detector import detect_line_segments
from segmentation.shape_detection import classify_shape


@dataclass
class Component:
    """Một khối được phát hiện trên ảnh."""

    node_id: str
    shape: str
    bbox: tuple[int, int, int, int]
    center: tuple[int, int]
    area: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def detect_components(binary: np.ndarray) -> list[Component]:
    """Tìm đường bao ngoài và lọc các thành phần quá nhỏ."""
    contours, _ = cv2.findContours(
        binary.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    image_area = binary.shape[0] * binary.shape[1]
    minimum_area = max(250.0, image_area * 0.00015)
    found: list[tuple[int, int, int, int, float, str]] = []
    for contour in contours:
        area = abs(cv2.contourArea(contour))
        if area < minimum_area:
            continue
        x, y, width, height = cv2.boundingRect(contour)
        if width < 18 or height < 14:
            continue
        shape = classify_shape(contour)
        if shape == "Không xác định":
            continue
        found.append((x, y, width, height, area, shape))

    found.sort(key=lambda item: (item[1], item[0]))
    return [
        Component(
            node_id=f"N{index}",
            shape=shape,
            bbox=(x, y, width, height),
            center=(x + width // 2, y + height // 2),
            area=float(area),
        )
        for index, (x, y, width, height, area, shape) in enumerate(found, 1)
    ]


def detect_connections(
    binary: np.ndarray, components: list[Component]
) -> list[dict[str, Any]]:
    """Tìm đoạn nối bằng kiểm tra đường thẳng theo tâm khối và Hough."""
    if len(components) < 2:
        return []
    line_mask = binary.copy()
    padding = max(3, round(min(binary.shape[:2]) * 0.006))
    for component in components:
        x, y, width, height = component.bbox
        x1, y1 = max(0, x + padding), max(0, y + padding)
        x2 = min(binary.shape[1], x + width - padding)
        y2 = min(binary.shape[0], y + height - padding)
        if x2 > x1 and y2 > y1:
            line_mask[y1:y2, x1:x2] = 0

    connections: dict[tuple[str, str], dict[str, Any]] = {}

    # Trường hợp sơ đồ thẳng hàng theo hàng/cột: kiểm tra trực tiếp phủ nét
    # giữa hai khung để nối ngay cả khi Hough không thấy một đoạn dài liên tục.
    for first_index, first in enumerate(components):
        for second in components[first_index + 1:]:
            dx = abs(first.center[0] - second.center[0])
            dy = abs(first.center[1] - second.center[1])
            if dx > 0.18 * min(binary.shape[1], binary.shape[0]) and dy > 0:
                continue
            if dy > 0.18 * min(binary.shape[1], binary.shape[0]) and dx > 0:
                continue
            if dx < 1 and dy < 1:
                continue
            center_distance = float(np.hypot(
                first.center[0] - second.center[0],
                first.center[1] - second.center[1],
            ))
            axis_scale = max(18.0, min(binary.shape[:2]) * 0.06)
            if center_distance > max(180.0, axis_scale * 8):
                continue
            outer_first, outer_second = _boundary_segment(first, second)
            coverage = _segment_coverage(line_mask, outer_first, outer_second)
            if coverage < 0.55:
                continue
            source, target = _orient_by_position(first, second)
            outer_first, outer_second = _boundary_segment(first, second)
            length = float(np.hypot(
                outer_second[0] - outer_first[0],
                outer_second[1] - outer_first[1],
            ))
            arrow_detected = detect_arrow_tip(
                line_mask,
                outer_first,
                outer_second,
            )
            connections[(source.node_id, target.node_id)] = build_connection(
                source.node_id,
                target.node_id,
                _direction(source.center, target.center),
                "geometric-axis",
                length,
                arrow_detected,
            )

    segments = detect_line_segments(binary)
    max_attach = max(24.0, min(binary.shape[:2]) * 0.08)
    for x1, y1, x2, y2 in segments:
        endpoints = [(x1, y1), (x2, y2)]
        endpoint_nodes = []
        for point in endpoints:
            candidates = sorted(
                ((_distance_to_box(point, component.bbox), component)
                 for component in components),
                key=lambda pair: pair[0],
            )
            if not candidates or candidates[0][0] > max_attach:
                endpoint_nodes.append(None)
            else:
                endpoint_nodes.append(candidates[0][1])
        first, second = endpoint_nodes
        if first is None or second is None or first.node_id == second.node_id:
            continue
        source, target = _orient_pair(first, second, endpoints)
        length = float(np.hypot(x2 - x1, y2 - y1))
        arrow_detected = detect_arrow_tip(
            line_mask,
            (x1, y1),
            (x2, y2),
        )
        key = (source.node_id, target.node_id)
        existing = connections.get(key)
        connection = build_connection(
            source.node_id,
            target.node_id,
            _direction(source.center, target.center),
            "Canny-Hough",
            length,
            arrow_detected,
        )
        if existing is None or connection["confidence"] > existing["confidence"]:
            connections[key] = connection
    return list(connections.values())


def _boundary_segment(
    first: Component, second: Component
) -> tuple[tuple[int, int], tuple[int, int]]:
    """Lấy hai điểm trên biên hai khung theo hướng nối."""
    fx, fy = first.center
    sx, sy = second.center
    dx, dy = sx - fx, sy - fy
    distance = max(1.0, float(np.hypot(dx, dy)))
    unit_x, unit_y = dx / distance, dy / distance

    def point_on_box(component: Component, direction_x: float, direction_y: float) -> tuple[int, int]:
        x, y, width, height = component.bbox
        scale_x = (width / 2.0) / max(abs(direction_x), 1e-6)
        scale_y = (height / 2.0) / max(abs(direction_y), 1e-6)
        scale = min(scale_x, scale_y)
        return (
            round(component.center[0] + direction_x * scale),
            round(component.center[1] + direction_y * scale),
        )

    start = point_on_box(first, unit_x, unit_y)
    end = point_on_box(second, -unit_x, -unit_y)
    return start, end


def _segment_coverage(
    line_mask: np.ndarray,
    first: tuple[int, int],
    second: tuple[int, int],
) -> float:
    """Đo tỷ lệ pixel nét trên đoạn nối ngắn giữa hai tâm khối."""
    x1, y1 = first
    x2, y2 = second
    length = max(1, int(round(np.hypot(x2 - x1, y2 - y1))))
    xs = np.rint(np.linspace(x1, x2, length)).astype(int)
    ys = np.rint(np.linspace(y1, y2, length)).astype(int)
    xs = np.clip(xs, 0, line_mask.shape[1] - 1)
    ys = np.clip(ys, 0, line_mask.shape[0] - 1)
    samples = line_mask[ys, xs] > 0
    if length < 20:
        return float(samples.mean())
    # Bỏ một phần đầu/cuối quanh tâm để chỉ tính phần đi qua khe nối.
    margin = min(length // 5, 12)
    inner = samples[margin:length - margin]
    return float(inner.mean()) if inner.size else 0.0


def _orient_by_position(
    first: Component, second: Component
) -> tuple[Component, Component]:
    """Ưu tiên hướng trên xuống, trái sang phải nếu hai khối tương ứng."""
    dy = second.center[1] - first.center[1]
    if abs(dy) >= 8:
        return (first, second) if dy > 0 else (second, first)
    dx = second.center[0] - first.center[0]
    if abs(dx) >= 8:
        return (first, second) if dx > 0 else (second, first)
    return first, second


def _distance_to_box(
    point: tuple[int, int], box: tuple[int, int, int, int]
) -> float:
    px, py = point
    x, y, width, height = box
    dx = max(x - px, 0, px - (x + width))
    dy = max(y - py, 0, py - (y + height))
    return float(np.hypot(dx, dy))


def _orient_pair(
    first: Component, second: Component, endpoints: list[tuple[int, int]]
) -> tuple[Component, Component]:
    first_point, second_point = endpoints
    if first_point[1] > second_point[1] + 6:
        return second, first
    if abs(first_point[1] - second_point[1]) <= 6 and first_point[0] > second_point[0]:
        return second, first
    return first, second


def _direction(source: tuple[int, int], target: tuple[int, int]) -> str:
    dx, dy = target[0] - source[0], target[1] - source[1]
    if abs(dx) > abs(dy) * 1.5:
        return "phải" if dx > 0 else "trái"
    if abs(dy) > abs(dx) * 1.5:
        return "xuống" if dy > 0 else "lên"
    return "chéo"


def annotate_components(
    image: np.ndarray,
    components: list[Component],
    connections: list[dict[str, Any]] | None = None,
) -> np.ndarray:
    """Vẽ cạnh, khung, mã nút và nhãn hình lên bản sao ảnh màu."""
    output = image.copy()
    height, width = output.shape[:2]
    scale = max(1.0, min(width, height) / 600.0)
    line_thickness = max(2, round(2 * scale))
    font_scale = max(0.55, 0.58 * scale)
    font_thickness = max(1, round(1.5 * scale))

    component_by_id = {component.node_id: component for component in components}
    for connection in connections or []:
        source = component_by_id.get(connection.get("source"))
        target = component_by_id.get(connection.get("target"))
        if source is None or target is None:
            continue
        cv2.arrowedLine(
            output,
            source.center,
            target.center,
            (238, 133, 35),
            line_thickness,
            cv2.LINE_AA,
            tipLength=max(0.018, min(0.035, 18.0 / max(height, width))),
        )

    for component in components:
        x, y, width, height = component.bbox
        color = (42, 126, 61)
        cv2.rectangle(
            output,
            (x, y),
            (x + width, y + height),
            color,
            line_thickness,
        )
        label = f"{component.node_id}  {component.shape}"
        (text_width, text_height), baseline = cv2.getTextSize(
            label,
            cv2.FONT_HERSHEY_SIMPLEX,
            font_scale,
            font_thickness,
        )
        label_x = x
        label_y = max(text_height + 8, y - 9)
        cv2.rectangle(
            output,
            (label_x, label_y - text_height - 7),
            (label_x + text_width + 12, label_y + baseline + 3),
            (255, 255, 255),
            cv2.FILLED,
        )
        cv2.rectangle(
            output,
            (label_x, label_y - text_height - 7),
            (label_x + text_width + 12, label_y + baseline + 3),
            color,
            max(1, round(line_thickness * 0.6)),
        )
        cv2.putText(
            output,
            label,
            (label_x + 6, label_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            font_scale,
            (25, 65, 35),
            font_thickness,
            cv2.LINE_AA,
        )
    return output