"""Tạo 20 ảnh sơ đồ khối tổng hợp có nhãn để kiểm thử tái lập.

Chạy: python images/generate_dataset.py
Ảnh và tệp nhãn được ghi vào images/input/generated_20.
"""

import csv
import json
import random
from pathlib import Path

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "input" / "generated_20"
TEMPLATES = {
    "G1_sequential": [
        ("start", (450, 90)), ("process", (450, 270)), ("end", (450, 450)),
    ],
    "G2_branching": [
        ("start", (450, 70)), ("decision", (450, 220)),
        ("process", (250, 400)), ("process", (650, 400)),
        ("end", (250, 570)), ("end", (650, 570)),
    ],
    "G3_converging": [
        ("start", (250, 90)), ("start", (650, 90)),
        ("process", (250, 270)), ("process", (650, 270)),
        ("process", (450, 450)), ("end", (450, 600)),
    ],
    "G4_loop": [
        ("start", (450, 70)), ("process", (450, 230)),
        ("decision", (450, 410)), ("end", (450, 590)),
    ],
}
EDGES = {
    "G1_sequential": [(0, 1), (1, 2)],
    "G2_branching": [(0, 1), (1, 2), (1, 3), (2, 4), (3, 5)],
    "G3_converging": [(0, 2), (1, 3), (2, 4), (3, 4), (4, 5)],
    "G4_loop": [(0, 1), (1, 2), (2, 1), (2, 3)],
}
LABELS = {
    "start": "Bắt đầu", "end": "Kết thúc",
    "process": "Xử lý", "decision": "Điều kiện",
}
SHAPES = {
    "start": "Bắt đầu/Kết thúc",
    "end": "Bắt đầu/Kết thúc",
    "process": "Quy trình",
    "decision": "Quyết định",
}


def _polygon(kind: str, center: tuple[int, int], scale: float) -> np.ndarray:
    x, y = center
    half_width = int(76 * scale)
    half_height = int(39 * scale)
    if kind in ("start", "end"):
        return cv2.ellipse2Poly(
            (x, y), (half_width, half_height), 0, 0, 360, 5
        ).reshape(-1, 1, 2)
    if kind == "decision":
        return np.array(
            [[x, y - int(62 * scale)], [x + int(84 * scale), y],
             [x, y + int(62 * scale)], [x - int(84 * scale), y]],
            dtype=np.int32,
        ).reshape(-1, 1, 2)
    return np.array(
        [[x - half_width, y - half_height], [x + half_width, y - half_height],
         [x + half_width, y + half_height], [x - half_width, y + half_height]],
        dtype=np.int32,
    ).reshape(-1, 1, 2)


def _draw_arrow(
    image: np.ndarray,
    start: tuple[int, int],
    end: tuple[int, int],
    start_kind: str,
    end_kind: str,
    scale: float,
) -> None:
    """Vẽ đoạn nối thẳng và chừa khe nhỏ trước biên các khối."""
    vector = np.array(end, dtype=float) - np.array(start, dtype=float)
    length = np.linalg.norm(vector)
    if length < 1:
        return
    unit = vector / length
    start_boundary = _shape_boundary_distance(start_kind, unit, scale)
    end_boundary = _shape_boundary_distance(end_kind, -unit, scale)
    shaft_length = length - start_boundary - end_boundary - 16
    arrow_clearance = max(5.0, min(30.0, shaft_length * 0.16 + 4.0))
    start_gap = start_boundary + 8
    end_gap = end_boundary + 8 + arrow_clearance
    if start_gap + end_gap >= length - 4:
        return
    p1 = tuple(np.round(np.array(start) + unit * start_gap).astype(int))
    p2 = tuple(np.round(np.array(end) - unit * end_gap).astype(int))
    cv2.arrowedLine(
        image, p1, p2, (0, 0, 0), max(2, round(3 * scale)),
        cv2.LINE_AA, tipLength=0.16,
    )


def _shape_boundary_distance(
    kind: str, direction: np.ndarray, scale: float
) -> float:
    dx, dy = abs(float(direction[0])), abs(float(direction[1]))
    half_width, half_height = 76 * scale, 39 * scale
    if kind == "decision":
        return 1.0 / (dx / (84 * scale) + dy / (62 * scale))
    if kind in ("start", "end"):
        return 1.0 / np.sqrt((dx / half_width) ** 2 + (dy / half_height) ** 2)
    return 1.0 / max(dx / half_width, dy / half_height)


def create_sample(
    template_name: str, index: int, seed: int
) -> tuple[np.ndarray, dict[str, object]]:
    rng = random.Random(seed)
    scale = rng.choice((0.82, 0.94, 1.0, 1.08))
    width = rng.choice((800, 900, 1000))
    height = rng.choice((650, 700, 800))
    canvas = np.full((height, width, 3), 255, dtype=np.uint8)
    nodes = TEMPLATES[template_name]
    points = []
    for kind, (base_x, base_y) in nodes:
        center = (
            round(base_x * width / 900 + rng.randint(-7, 7)),
            round(base_y * height / 700 + rng.randint(-7, 7)),
        )
        points.append(center)
    for source, target in EDGES[template_name]:
        _draw_arrow(
            canvas, points[source], points[target],
            nodes[source][0], nodes[target][0], scale,
        )
    ground_truth_nodes = []
    for node_index, (kind, _) in enumerate(nodes):
        polygon = _polygon(kind, points[node_index], scale)
        cv2.polylines(canvas, [polygon], True, (0, 0, 0), max(2, round(3 * scale)))
        x, y, box_width, box_height = cv2.boundingRect(polygon)
        ground_truth_nodes.append({
            "shape": SHAPES[kind],
            "bbox": [int(x), int(y), int(box_width), int(box_height)],
        })
        text = LABELS[kind]
        text_size = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.43, 1)[0]
        origin = (
            points[node_index][0] - text_size[0] // 2,
            points[node_index][1] + text_size[1] // 2,
        )
        cv2.putText(
            canvas, text, origin, cv2.FONT_HERSHEY_SIMPLEX, 0.43,
            (0, 0, 0), 1, cv2.LINE_AA,
        )

    variant = index % 4
    if variant == 1:
        noise = np.random.default_rng(seed).normal(0, 5, canvas.shape)
        canvas = np.clip(canvas.astype(float) + noise, 0, 255).astype(np.uint8)
    elif variant == 2:
        canvas = cv2.GaussianBlur(canvas, (3, 3), 0.7)
    elif variant == 3:
        canvas = cv2.resize(canvas, None, fx=0.85, fy=0.85)
        for node in ground_truth_nodes:
            x, y, box_width, box_height = node["bbox"]
            node["bbox"] = [
                round(x * 0.85), round(y * 0.85),
                round(box_width * 0.85), round(box_height * 0.85),
            ]
    truth = {
        "file": f"{template_name}_{index:02d}.png",
        "template": template_name,
        "node_count": len(nodes),
        "edge_count": len(EDGES[template_name]),
        "quality_variant": ("clean", "noise", "blur", "resized")[variant],
        "ground_truth_nodes": ground_truth_nodes,
        "ground_truth_edges": EDGES[template_name],
    }
    return canvas, truth


def generate_dataset() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    manifest_path = OUTPUT / "labels.csv"
    with manifest_path.open("w", newline="", encoding="utf-8-sig") as file:
        fields = [
            "file", "template", "node_count", "edge_count", "quality_variant",
            "ground_truth_nodes", "ground_truth_edges",
        ]
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        sample_number = 0
        for template_name in TEMPLATES:
            for repetition in range(5):
                sample_number += 1
                image, label = create_sample(
                    template_name, sample_number, seed=2026 + sample_number
                )
                output_path = OUTPUT / str(label["file"])
                if not cv2.imwrite(str(output_path), image):
                    raise OSError(f"Không ghi được ảnh: {output_path}")
                csv_label = dict(label)
                csv_label["ground_truth_nodes"] = json.dumps(
                    label["ground_truth_nodes"], ensure_ascii=False
                )
                csv_label["ground_truth_edges"] = json.dumps(
                    label["ground_truth_edges"]
                )
                writer.writerow(csv_label)
    print(f"Generated 20 synthetic labeled images in: {OUTPUT}")
    print("Synthetic test data is not a measured experimental result.")


if __name__ == "__main__":
    generate_dataset()
