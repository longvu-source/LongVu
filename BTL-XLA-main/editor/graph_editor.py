"""Các thao tác chỉnh sửa đồ thị, không thay đổi ảnh gốc."""

from typing import Iterable

import networkx as nx


SHAPE_NAMES = (
    "Bắt đầu/Kết thúc",
    "Quy trình",
    "Quyết định",
    "Đầu vào/Đầu ra",
    "Connector",
    "Không xác định",
)


def change_node_shape(graph: nx.DiGraph, node_id: str, shape: str) -> None:
    if node_id not in graph:
        raise KeyError(f"Không tìm thấy node {node_id}.")
    graph.nodes[node_id]["shape"] = shape


def add_node(
    graph: nx.DiGraph,
    node_id: str,
    shape: str = "Quy trình",
    center: tuple[int, int] = (0, 0),
) -> None:
    if not node_id:
        raise ValueError("ID node không được rỗng.")
    if node_id in graph:
        raise ValueError(f"Node {node_id} đã tồn tại.")
    graph.add_node(
        node_id,
        shape=shape,
        center=center,
        bbox=(center[0] - 50, center[1] - 30, 100, 60),
        area=6000.0,
    )


def remove_node(graph: nx.DiGraph, node_id: str) -> None:
    if node_id not in graph:
        raise KeyError(f"Không tìm thấy node {node_id}.")
    graph.remove_node(node_id)


def add_edge(
    graph: nx.DiGraph,
    source: str,
    target: str,
    direction: str = "không xác định",
) -> None:
    if source not in graph or target not in graph:
        raise KeyError("Node nguồn hoặc node đích không tồn tại.")
    if source == target:
        raise ValueError("Không tạo edge tự nối.")
    graph.add_edge(source, target, direction=direction, method="manual")


def remove_edge(graph: nx.DiGraph, source: str, target: str) -> None:
    if not graph.has_edge(source, target):
        raise KeyError(f"Không tìm thấy edge {source} -> {target}.")
    graph.remove_edge(source, target)


def change_edge_direction(
    graph: nx.DiGraph,
    source: str,
    target: str,
    direction: str,
) -> None:
    if not graph.has_edge(source, target):
        raise KeyError(f"Không tìm thấy edge {source} -> {target}.")
    graph.edges[source, target]["direction"] = direction
