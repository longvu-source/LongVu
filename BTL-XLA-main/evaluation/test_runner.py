"""Chạy đánh giá dataset thực theo nhãn CSV."""

import csv
import json
import time
from pathlib import Path
from typing import Any

import cv2
import networkx as nx
import numpy as np

from config.settings import ProcessingSettings
from evaluation.metrics import intersection_over_union, precision_recall_f1
from graph.graph_builder import build_flowchart_graph
from graph.graph_matching import rank_references
from graph.graph_templates import load_templates
from preprocessing.grayscale import convert_to_grayscale
from preprocessing.noise_removal import gaussian_blur
from preprocessing.threshold import clean_binary, make_binary
from segmentation.contour_detection import detect_components, detect_connections


def run_evaluation(dataset_directory: str | Path) -> dict[str, Any]:
    dataset = Path(dataset_directory)
    manifest = dataset / "labels.csv"
    if not manifest.exists():
        raise FileNotFoundError(
            f"Không tìm thấy labels.csv tại {manifest}. "
            "Bộ dữ liệu phải được tạo và gán nhãn trước."
        )
    templates = load_templates()
    totals = {
        "image_count": 0,
        "true_node": 0,
        "predicted_node": 0,
        "actual_node": 0,
        "true_edge": 0,
        "predicted_edge": 0,
        "actual_edge": 0,
        "shape_correct": 0,
        "template_correct": 0,
    }
    durations = []

    with manifest.open("r", encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        image_path = dataset / str(row["file"])
        encoded = np.fromfile(image_path, dtype=np.uint8)
        image = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError(f"Không đọc được ảnh nhãn: {image_path}")

        started = time.perf_counter()
        gray = convert_to_grayscale(image)
        blurred = gaussian_blur(gray)
        binary = clean_binary(make_binary(blurred))
        components = detect_components(binary)
        connections = detect_connections(binary, components)
        graph = build_flowchart_graph(components, connections)
        matches = rank_references(graph, templates)
        durations.append(time.perf_counter() - started)

        truth_nodes = json.loads(row["ground_truth_nodes"])
        truth_edges = [tuple(edge) for edge in json.loads(row["ground_truth_edges"])]
        predicted_to_truth: dict[int, int] = {}
        occupied_truth: set[int] = set()
        for prediction_index, component in enumerate(components):
            candidates = [
                (intersection_over_union(component.bbox, truth["bbox"]), truth_index)
                for truth_index, truth in enumerate(truth_nodes)
            ]
            if not candidates:
                continue
            candidates.sort(reverse=True)
            score, truth_index = candidates[0]
            if score >= 0.5 and truth_index not in occupied_truth:
                predicted_to_truth[prediction_index] = truth_index
                occupied_truth.add(truth_index)
                if component.shape == truth_nodes[truth_index]["shape"]:
                    totals["shape_correct"] += 1

        matched_truth = set(predicted_to_truth.values())
        matched_predictions = set(predicted_to_truth.keys())
        totals["actual_node"] += len(matched_predictions)
        totals["predicted_node"] += len(components)
        totals["true_node"] += len(truth_nodes)
        totals["image_count"] += 1

        predicted_edges = {(edge["source"], edge["target"]) for edge in connections}
        mapped_truth_edges = set()
        for source_index, target_index in truth_edges:
            prediction_source = next(
                (
                    components[prediction_index].node_id
                    for prediction_index, truth_index in predicted_to_truth.items()
                    if truth_index == source_index
                ),
                None,
            )
            prediction_target = next(
                (
                    components[prediction_index].node_id
                    for prediction_index, truth_index in predicted_to_truth.items()
                    if truth_index == target_index
                ),
                None,
            )
            if prediction_source and prediction_target:
                mapped_truth_edges.add((prediction_source, prediction_target))
        matched_edges = predicted_edges & mapped_truth_edges
        totals["predicted_edge"] += len(predicted_edges)
        totals["true_edge"] += len(truth_edges)
        totals["actual_edge"] = totals.get("actual_edge", 0) + len(matched_edges)

        template_name = str(row.get("template", ""))
        template_names = {
            "G1_sequential": "G1 - Sơ đồ tuần tự",
            "G2_branching": "G2 - Sơ đồ phân nhánh",
            "G3_converging": "G3 - Sơ đồ hội tụ",
            "G4_loop": "G4 - Sơ đồ vòng lặp",
            "G5_combined": "G5 - Sơ đồ kết hợp",
        }
        if matches and matches[0]["template"] == template_names.get(template_name):
            totals["template_correct"] += 1

    node_metrics = precision_recall_f1(
        totals["actual_node"],
        totals["predicted_node"] - totals["actual_node"],
        totals["true_node"] - totals["actual_node"],
    )
    edge_metrics = precision_recall_f1(
        totals["actual_edge"],
        totals["predicted_edge"] - totals["actual_edge"],
        totals["true_edge"] - totals["actual_edge"],
    )
    mean_time = sum(durations) / len(durations) if durations else 0.0
    return {
        "dataset": str(dataset),
        "image_count": totals["image_count"],
        "node_metrics": node_metrics,
        "edge_metrics": edge_metrics,
        "shape_accuracy": (
            totals["shape_correct"] / totals["actual_node"]
            if totals["actual_node"] else 0.0
        ),
        "template_accuracy": (
            totals["template_correct"] / totals["image_count"]
            if totals["image_count"] else 0.0
        ),
        "mean_processing_seconds": mean_time,
        "note": "Chỉ ghi số liệu thực đo; chưa xem điểm tương đồng là độ chính xác.",
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Chạy đánh giá dataset có ground-truth bằng labels.csv",
    )
    parser.add_argument(
        "dataset",
        help="Thư mục chứa labels.csv và các ảnh",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Tệp JSON kết quả; mặc định evaluation_report.json trong thư mục dataset",
    )
    arguments = parser.parse_args()
    result = run_evaluation(arguments.dataset)
    dataset = Path(arguments.dataset)
    output = Path(arguments.output) if arguments.output else dataset / "evaluation_report.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
