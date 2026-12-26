"""Kiểm thử các giai đoạn mở rộng: chỉnh sửa, export, validation và nhận dạng."""

import json
import tempfile
import unittest
from pathlib import Path

import networkx as nx

from editor.graph_editor import add_edge, add_node, remove_node
from export.data_exporter import (
    export_graph_json,
    load_graph_json,
)
from graph.graph_templates import load_templates
from graph.graph_validator import validate_graph
from recognition.flowchart_recognizer import recognize_flowchart
from export.report_generator import export_html_report, export_pdf_report
import numpy as np


class ExtendedApplicationTests(unittest.TestCase):
    def test_templates_include_five_required_structures(self) -> None:
        templates = load_templates()
        self.assertEqual(len(templates), 5)
        self.assertIn("G5 - Sơ đồ kết hợp", templates)

    def test_manual_graph_edit_synchronizes_edges(self) -> None:
        graph = nx.DiGraph()
        graph.add_node("N1", shape="Bắt đầu/Kết thúc")
        graph.add_node("N2", shape="Quy trình")
        add_edge(graph, "N1", "N2")
        self.assertTrue(graph.has_edge("N1", "N2"))
        remove_node(graph, "N2")
        self.assertFalse(graph.has_node("N2"))

    def test_validator_detects_isolated_node(self) -> None:
        graph = nx.DiGraph()
        graph.add_node("N1", shape="Quy trình")
        graph.add_node("N2", shape="Không xác định")
        report = validate_graph(graph)
        self.assertFalse(report["valid"])
        self.assertIn("N1", report["isolated_nodes"])
        self.assertIn("N2", report["unknown_nodes"])

    def test_recognizer_reports_insufficient_data(self) -> None:
        graph = nx.DiGraph()
        graph.add_node("N1", shape="Bắt đầu/Kết thúc")
        report = recognize_flowchart(graph, load_templates())
        self.assertEqual(report["status"], "không đủ dữ liệu")
        self.assertIsNone(report["best_match"])

    def test_graph_json_round_trip(self) -> None:
        graph = nx.DiGraph()
        graph.add_node("N1", shape="Quy trình", center=(10, 20))
        graph.add_node("N2", shape="Bắt đầu/Kết thúc", center=(10, 100))
        graph.add_edge("N1", "N2", direction="xuống")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "graph.json"
            export_graph_json(path, graph)
            loaded = load_graph_json(path)
            self.assertTrue(nx.is_isomorphic(graph, loaded))
            self.assertEqual(loaded.edges["N1", "N2"]["direction"], "xuống")

    def test_html_and_pdf_reports_are_created(self) -> None:
        report = {
            "source": "test.png",
            "elapsed_seconds": 0.25,
            "node_count": 2,
            "edge_count": 1,
            "best_match": "G1 - Sơ đồ tuần tự",
            "matches": [],
            "warnings": [],
        }
        image = np.full((100, 150, 3), 255, dtype=np.uint8)
        with tempfile.TemporaryDirectory() as directory:
            html_path = Path(directory) / "report.html"
            pdf_path = Path(directory) / "report.pdf"
            export_html_report(html_path, report, image)
            export_pdf_report(pdf_path, report, image)
            self.assertGreater(html_path.stat().st_size, 100)
            self.assertGreater(pdf_path.stat().st_size, 100)


if __name__ == "__main__":
    unittest.main()
