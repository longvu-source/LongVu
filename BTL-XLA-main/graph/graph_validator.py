"""Kiểm tra lỗi cấu trúc đồ thị."""

from typing import Any

import networkx as nx


def validate_graph(graph: nx.DiGraph) -> dict[str, Any]:
    """Trả về node cô lập, edge trùng logic và danh sách cảnh báo."""
    isolated = sorted(list(nx.isolates(graph)))
    duplicate_edges = []
    seen = set()
    for source, target in graph.edges():
        pair = (source, target)
        if pair in seen:
            duplicate_edges.append(pair)
        seen.add(pair)
    abnormal = [
        node for node, data in graph.nodes(data=True)
        if data.get("shape") in (None, "", "Không xác định")
    ]
    warnings = []
    if isolated:
        warnings.append(f"Có {len(isolated)} node cô lập: {isolated}")
    if duplicate_edges:
        warnings.append(f"Có {len(duplicate_edges)} edge trùng: {duplicate_edges}")
    if abnormal:
        warnings.append(f"Có {len(abnormal)} node hình dạng chưa xác định.")
    if graph.number_of_nodes() < 2:
        warnings.append("Dữ liệu không đủ để nhận dạng cấu trúc.")
    return {
        "valid": not warnings,
        "isolated_nodes": isolated,
        "duplicate_edges": duplicate_edges,
        "unknown_nodes": abnormal,
        "warnings": warnings,
    }
