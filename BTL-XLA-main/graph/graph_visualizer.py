"""Trực quan hóa đồ thị dùng trong giao diện hoặc xuất ảnh."""

import matplotlib
from matplotlib.figure import Figure
import networkx as nx


def render_graph(graph: nx.DiGraph, figure: Figure | None = None) -> Figure:
    """Vẽ Directed Graph bằng NetworkX; không sửa dữ liệu đồ thị."""
    figure = figure or Figure(figsize=(6.2, 4.0), dpi=100, tight_layout=True)
    figure.clear()
    axis = figure.add_subplot(111)
    axis.axis("off")
    if graph.number_of_nodes() == 0:
        axis.text(0.5, 0.5, "Chưa có node", ha="center", va="center")
        return figure
    positions = {
        node: (data["center"][0], -data["center"][1])
        for node, data in graph.nodes(data=True)
        if "center" in data
    }
    missing = [node for node in graph.nodes if node not in positions]
    if missing:
        remaining = nx.spring_layout(graph)
        positions.update(remaining)
    labels = {
        node: f"{node}\n{data.get('shape', 'Unknown')}"
        for node, data in graph.nodes(data=True)
    }
    nx.draw_networkx_edges(
        graph, positions, axis, edge_color="#64748b", width=2,
        arrows=True, arrowsize=18, arrowstyle="-|>",
    )
    nx.draw_networkx_nodes(
        graph, positions, axis, node_color="#dbeafe",
        edgecolors="#334155", linewidths=1.5, node_size=1700,
    )
    nx.draw_networkx_labels(
        graph, positions, labels, axis, font_size=8,
    )
    return figure
