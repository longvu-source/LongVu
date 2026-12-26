"""So sánh cấu trúc đồ thị bằng Graph Edit Distance."""

from typing import Any

import networkx as nx


def compare_graphs(
    source: nx.DiGraph,
    reference: nx.DiGraph,
    timeout_seconds: float = 2.0,
    node_substitution_weight: float = 0.75,
    edge_substitution_weight: float = 0.25,
) -> dict[str, Any]:
    """Tính GED có hướng, chi phí nút theo loại hình và chuẩn hóa điểm 0-100.

    Điểm tương đồng là thước đo so sánh, không phải độ chính xác phân loại.
    """
    if not isinstance(source, nx.DiGraph) or not isinstance(reference, nx.DiGraph):
        raise TypeError("Graph Edit Distance yêu cầu hai đồ thị có hướng DiGraph.")
    if timeout_seconds <= 0:
        raise ValueError("Thời gian chờ GED phải lớn hơn 0.")
    if node_substitution_weight < 0 or edge_substitution_weight < 0:
        raise ValueError("Trọng số GED không được âm.")

    def node_substitution_cost(left: dict[str, Any], right: dict[str, Any]) -> float:
        return 0.0 if left.get("shape") == right.get("shape") else node_substitution_weight

    def edge_substitution_cost(_left: dict[str, Any], _right: dict[str, Any]) -> float:
        return edge_substitution_weight

    identical_structure = nx.is_isomorphic(
        source,
        reference,
        node_match=lambda left, right: left.get("shape") == right.get("shape"),
    )
    distance = 0.0 if identical_structure else nx.graph_edit_distance(
        source,
        reference,
        node_subst_cost=node_substitution_cost,
        edge_subst_cost=edge_substitution_cost,
        timeout=timeout_seconds,
    )
    if distance is None:
        raise TimeoutError(
            f"Không tính được GED trong {timeout_seconds:g} giây; "
            "hãy dùng sơ đồ nhỏ hơn hoặc tăng thời gian chờ."
        )

    maximum_cost = max(
        source.number_of_nodes() + reference.number_of_nodes()
        + source.number_of_edges() + reference.number_of_edges(),
        1,
    )
    similarity = max(0.0, 100.0 * (1.0 - float(distance) / maximum_cost))
    return {
        "ged": float(distance),
        "similarity": similarity,
        "source_nodes": source.number_of_nodes(),
        "reference_nodes": reference.number_of_nodes(),
        "source_edges": source.number_of_edges(),
        "reference_edges": reference.number_of_edges(),
        "structure_used": True,
    }


def rank_references(
    source: nx.DiGraph,
    references: dict[str, nx.DiGraph],
    timeout_seconds: float = 2.0,
    node_substitution_weight: float = 0.75,
    edge_substitution_weight: float = 0.25,
) -> list[dict[str, Any]]:
    """So sánh với tất cả mẫu, sắp xếp theo GED tăng dần."""
    results = []
    for name, reference in references.items():
        result = compare_graphs(
            source,
            reference,
            timeout_seconds,
            node_substitution_weight,
            edge_substitution_weight,
        )
        result["template"] = name
        results.append(result)
    return sorted(results, key=lambda item: (item["ged"], item["template"]))