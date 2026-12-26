"""Xây dựng đồ thị có hướng từ các khối và đoạn nối đã phát hiện."""

from typing import Any

import networkx as nx

from segmentation.contour_detection import Component


def build_flowchart_graph(
    components: list[Component], connections: list[dict[str, Any]]
) -> nx.DiGraph:
    """Tạo DiGraph, giữ hình dạng, vị trí và bounding box làm thuộc tính nút."""
    graph = nx.DiGraph()
    known_ids = {component.node_id for component in components}
    for component in components:
        graph.add_node(
            component.node_id,
            shape=component.shape,
            center=component.center,
            bbox=component.bbox,
            area=component.area,
        )
    for connection in connections:
        source, target = connection["source"], connection["target"]
        if source not in known_ids or target not in known_ids:
            raise ValueError(f"Cạnh tham chiếu nút không tồn tại: {source} -> {target}")
        if source == target:
            continue
        graph.add_edge(
            source, target,
            direction=connection.get("direction", "không xác định"),
            method=connection.get("method", "unknown"),
        )
    graph.graph["directed"] = True
    return graph