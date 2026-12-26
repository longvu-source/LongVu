"""Điều phối nhận dạng từ đồ thị đã xây dựng."""

from typing import Any

import networkx as nx

from graph.graph_matching import rank_references
from graph.graph_validator import validate_graph


def recognize_flowchart(
    graph: nx.DiGraph,
    templates: dict[str, nx.DiGraph],
    timeout_seconds: float = 2.0,
) -> dict[str, Any]:
    """Trả về cảnh báo, xếp hạng mẫu và kết quả tốt nhất."""
    validation = validate_graph(graph)
    if graph.number_of_nodes() < 2:
        return {
            "status": "không đủ dữ liệu",
            "best_match": None,
            "matches": [],
            "validation": validation,
        }
    matches = rank_references(graph, templates, timeout_seconds)
    best = matches[0] if matches else None
    status = "có thể nhận dạng" if best is not None else "không nhận dạng được"
    return {
        "status": status,
        "best_match": best,
        "matches": matches,
        "validation": validation,
    }
