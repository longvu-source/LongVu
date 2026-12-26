"""Kiểm thử các thành phần cốt lõi không phụ thuộc giao diện."""

import unittest

import networkx as nx
import numpy as np

from graph.graph_matching import compare_graphs
from graph.graph_templates import load_templates
from preprocessing.grayscale import convert_to_grayscale
from preprocessing.noise_removal import gaussian_blur
from preprocessing.threshold import clean_binary, make_binary
from segmentation.contour_detection import detect_components, detect_connections
import cv2


class ImagePipelineTests(unittest.TestCase):
    def test_preprocessing_returns_valid_binary_image(self) -> None:
        image = np.full((220, 320, 3), 255, dtype=np.uint8)
        cv2.rectangle(image, (80, 65), (240, 155), (0, 0, 0), 3)
        gray = convert_to_grayscale(image)
        blurred = gaussian_blur(gray)
        binary = clean_binary(make_binary(blurred))
        self.assertEqual(gray.shape, (220, 320))
        self.assertEqual(binary.dtype, np.uint8)
        self.assertTrue(set(np.unique(binary)).issubset({0, 255}))
        components = detect_components(binary)
        self.assertEqual(len(components), 1)
        self.assertEqual(components[0].shape, "Quy trình")

    def test_grayscale_input_is_supported(self) -> None:
        gray = np.full((20, 20), 128, dtype=np.uint8)
        np.testing.assert_array_equal(convert_to_grayscale(gray), gray)

    def test_hough_connects_two_separated_process_blocks(self) -> None:
        image = np.zeros((420, 400), dtype=np.uint8)
        cv2.rectangle(image, (120, 55), (280, 145), 255, 3)
        cv2.rectangle(image, (120, 275), (280, 365), 255, 3)
        cv2.line(image, (200, 153), (200, 267), 255, 3)
        components = detect_components(image)
        connections = detect_connections(image, components)
        self.assertEqual(len(components), 2)
        self.assertEqual(len(connections), 1)

    def test_near_round_contour_is_classified_as_connector(self) -> None:
        contour = cv2.ellipse2Poly(
            (100, 100),
            (25, 25),
            0,
            0,
            360,
            5,
        ).reshape(-1, 1, 2)
        from segmentation.shape_detection import classify_shape
        self.assertEqual(classify_shape(contour), "Connector")

    def test_parallelogram_is_classified_as_input_output(self) -> None:
        contour = np.array(
            [[[30, 40]], [[150, 40]], [[130, 100]], [[10, 100]]],
            dtype=np.int32,
        )
        from segmentation.shape_detection import classify_shape
        self.assertEqual(classify_shape(contour), "Đầu vào/Đầu ra")


class GraphTests(unittest.TestCase):
    def test_reference_templates_load(self) -> None:
        templates = load_templates()
        self.assertGreaterEqual(len(templates), 4)
        self.assertTrue(all(isinstance(graph, nx.DiGraph) for graph in templates.values()))
        self.assertIn("G5 - Sơ đồ kết hợp", templates)

    def test_ged_uses_directed_structure(self) -> None:
        left = nx.DiGraph()
        left.add_node("a", shape="Quy trình")
        left.add_node("b", shape="Quy trình")
        left.add_node("c", shape="Quy trình")
        left.add_edges_from([("a", "b"), ("b", "c")])
        same = nx.relabel_nodes(left, {"a": "x", "b": "y", "c": "z"})
        different = nx.DiGraph()
        different.add_nodes_from(
            (node, {"shape": "Quy trình"}) for node in ("x", "y", "z")
        )
        different.add_edges_from([("x", "y"), ("x", "z")])
        self.assertEqual(compare_graphs(left, same)["ged"], 0.0)
        self.assertGreater(compare_graphs(left, different)["ged"], 0.0)
        self.assertTrue(compare_graphs(left, different)["structure_used"])


if __name__ == "__main__":
    unittest.main()
