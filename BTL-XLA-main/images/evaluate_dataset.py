"""Đo pipeline trên bộ dữ liệu tổng hợp có nhãn."""

import csv
import json
import sys
import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from graph.graph_builder import build_flowchart_graph
from graph.graph_matching import rank_references
from graph.graph_templates import load_templates
from preprocessing.grayscale import convert_to_grayscale
from preprocessing.noise_removal import gaussian_blur
from preprocessing.threshold import clean_binary, make_binary
from segmentation.contour_detection import detect_components, detect_connections


DATASET = Path(__file__).resolve().parent / "input" / "generated_20"
TEMPLATE_NAMES = {
    "G1_sequential": "G1 - Sơ đồ tuần tự",
    "G2_branching": "G2 - Sơ đồ phân nhánh",
    "G3_converging": "G3 - Sơ đồ hội tụ",
    "G4_loop": "G4 - Sơ đồ vòng lặp",
}


def _iou(
    left: tuple[int, int, int, int], right: list[int]
) -> float:
    lx, ly, lw, lh = left
    rx, ry, rw, rh = right
    x1, y1 = max(lx, rx), max(ly, ry)
    x2, y2 = min(lx + lw, rx + rw), min(ly + lh, ry + rh)
    intersection = max(0, x2 - x1) * max(0, y2 - y1)
    union = lw * lh + rw * rh - intersection
    return intersection / union if union else 0.0


def _match_components(
    predicted: list[Any], truth: list[dict[str, Any]], threshold: float = 0.5
) -> tuple[dict[int, str], int, int]:
    candidates = sorted(
        (
            (_iou(component.bbox, node["bbox"]), node_index, component_index)
            for node_index, node in enumerate(truth)
            for component_index, component in enumerate(predicted)
        ),
        reverse=True,
    )
    assigned_truth: set[int] = set()
    assigned_prediction: set[int] = set()
    gt_to_node_id: dict[int, str] = {}
    class_correct = 0
    for score, truth_index, prediction_index in candidates:
        if score < threshold:
            break
        if truth_index in assigned_truth or prediction_index in assigned_prediction:
            continue
        assigned_truth.add(truth_index)
        assigned_prediction.add(prediction_index)
        component = predicted[prediction_index]
        gt_to_node_id[truth_index] = component.node_id
        class_correct += int(component.shape == truth[truth_index]["shape"])
    return gt_to_node_id, len(assigned_prediction), class_correct


def evaluate() -> dict[str, Any]:
    manifest = DATASET / "labels.csv"
    if not manifest.exists():
        raise FileNotFoundError(
            "Không tìm thấy bộ dữ liệu; chạy python images/generate_dataset.py trước."
        )
    templates = load_templates()
    totals = {
        "images": 0, "gt_nodes": 0, "pred_nodes": 0, "matched_nodes": 0,
        "class_correct": 0, "gt_edges": 0, "pred_edges": 0, "correct_edges": 0,
        "recognition_correct": 0,
    }
    durations = []
    with manifest.open("r", encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            image_path = DATASET / row["file"]
            encoded = np.fromfile(image_path, dtype=np.uint8)
            image = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
            if image is None:
                raise ValueError(f"Không đọc được ảnh trong bộ dữ liệu: {image_path}")
            started = time.perf_counter()
            binary = clean_binary(make_binary(
                gaussian_blur(convert_to_grayscale(image))
            ))
            components = detect_components(binary)
            connections = detect_connections(binary, components)
            graph = build_flowchart_graph(components, connections)
            ranking = rank_references(graph, templates)
            durations.append(time.perf_counter() - started)

            truth_nodes = json.loads(row["ground_truth_nodes"])
            truth_edges = [tuple(edge) for edge in json.loads(row["ground_truth_edges"])]
            mapping, matched, class_correct = _match_components(
                components, truth_nodes
            )
            predicted_edges = {
                (edge["source"], edge["target"]) for edge in connections
            }
            mapped_truth_edges = {
                (mapping[source], mapping[target])
                for source, target in truth_edges
                if source in mapping and target in mapping
            }
            totals["images"] += 1
            totals["gt_nodes"] += len(truth_nodes)
            totals["pred_nodes"] += len(components)
            totals["matched_nodes"] += matched
            totals["class_correct"] += class_correct
            totals["gt_edges"] += len(truth_edges)
            totals["pred_edges"] += len(predicted_edges)
            totals["correct_edges"] += len(predicted_edges & mapped_truth_edges)
            totals["recognition_correct"] += int(
                bool(ranking)
                and ranking[0]["template"] == TEMPLATE_NAMES[row["template"]]
            )

    node_precision = _ratio(totals["matched_nodes"], totals["pred_nodes"])
    node_recall = _ratio(totals["matched_nodes"], totals["gt_nodes"])
    edge_precision = _ratio(totals["correct_edges"], totals["pred_edges"])
    edge_recall = _ratio(totals["correct_edges"], totals["gt_edges"])
    results = {
        "dataset": str(DATASET),
        "images": totals["images"],
        "component_precision": node_precision,
        "component_recall": node_recall,
        "component_f1": _f1(node_precision, node_recall),
        "shape_accuracy_on_matched_components": _ratio(
            totals["class_correct"], totals["matched_nodes"]
        ),
        "edge_precision": edge_precision,
        "edge_recall": edge_recall,
        "edge_f1": _f1(edge_precision, edge_recall),
        "template_recognition_accuracy": _ratio(
            totals["recognition_correct"], totals["images"]
        ),
        "mean_processing_seconds": (
            sum(durations) / len(durations) if durations else 0.0
        ),
        "note": "Metrics are measured only on this synthetic dataset.",
    }
    report_path = DATASET / "evaluation.json"
    report_path.write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return results


def _ratio(numerator: int, denominator: int) -> float:
    return numerator / denominator if denominator else 0.0


def _f1(precision: float, recall: float) -> float:
    return 2 * precision * recall / (precision + recall) if precision + recall else 0.0


if __name__ == "__main__":
    print(json.dumps(evaluate(), ensure_ascii=False, indent=2))
