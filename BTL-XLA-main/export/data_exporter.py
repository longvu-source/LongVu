"""Xuất Node/Edge, JSON và Excel."""

import json
from pathlib import Path
from typing import Any

import networkx as nx
import pandas as pd


def export_nodes_edges_csv(
    path: str | Path,
    graph: nx.DiGraph,
) -> tuple[Path, Path]:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    node_path = target.with_name(target.stem + "_nodes.csv")
    edge_path = target.with_name(target.stem + "_edges.csv")
    nodes = [
        {
            "ID": node,
            "Loại ký hiệu": data.get("shape", ""),
            "X": data.get("center", (None, None))[0],
            "Y": data.get("center", (None, None))[1],
            "Bounding width": data.get("bbox", (0, 0, 0, 0))[2],
            "Bounding height": data.get("bbox", (0, 0, 0, 0))[3],
            "Diện tích": data.get("area", 0),
        }
        for node, data in graph.nodes(data=True)
    ]
    edges = [
        {
            "Nguồn": source,
            "Đích": target_node,
            "Hướng": data.get("direction", "không xác định"),
            "Phương pháp": data.get("method", ""),
        }
        for source, target_node, data in graph.edges(data=True)
    ]
    pd.DataFrame(nodes).to_csv(node_path, index=False, encoding="utf-8-sig")
    pd.DataFrame(edges).to_csv(edge_path, index=False, encoding="utf-8-sig")
    return node_path, edge_path


def export_excel(
    path: str | Path,
    graph: nx.DiGraph,
    matches: list[dict[str, Any]],
) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(target, engine="openpyxl") as writer:
        node_rows = [
            {
                "ID": node,
                "Loại ký hiệu": data.get("shape", ""),
                "X": data.get("center", (None, None))[0],
                "Y": data.get("center", (None, None))[1],
                "Bounding width": data.get("bbox", (0, 0, 0, 0))[2],
                "Bounding height": data.get("bbox", (0, 0, 0, 0))[3],
                "Diện tích": data.get("area", 0),
            }
            for node, data in graph.nodes(data=True)
        ]
        edge_rows = [
            {
                "Nguồn": source,
                "Đích": target_node,
                "Hướng": data.get("direction", "không xác định"),
                "Phương pháp": data.get("method", ""),
            }
            for source, target_node, data in graph.edges(data=True)
        ]
        pd.DataFrame(node_rows).to_excel(writer, sheet_name="Node", index=False)
        pd.DataFrame(edge_rows).to_excel(writer, sheet_name="Edge", index=False)
        pd.DataFrame(matches).to_excel(writer, sheet_name="So sánh mẫu", index=False)
    return target


def export_graph_json(path: str | Path, graph: nx.DiGraph) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "directed": True,
        "nodes": [
            {"id": node, **data}
            for node, data in graph.nodes(data=True)
        ],
        "edges": [
            {"source": source, "target": target_node, **data}
            for source, target_node, data in graph.edges(data=True)
        ],
    }
    target.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=_json_default),
        encoding="utf-8",
    )
    return target


def load_graph_json(path: str | Path) -> nx.DiGraph:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    graph = nx.DiGraph()
    for node in payload.get("nodes", []):
        node_id = str(node["id"])
        attributes = {key: value for key, value in node.items() if key != "id"}
        graph.add_node(node_id, **attributes)
    for edge in payload.get("edges", []):
        source = str(edge["source"])
        target_node = str(edge["target"])
        if source not in graph or target_node not in graph:
            raise ValueError(f"Edge tải lại tham chiếu node không tồn tại: {source}->{target_node}")
        attributes = {
            key: value for key, value in edge.items()
            if key not in {"source", "target"}
        }
        graph.add_edge(source, target_node, **attributes)
    graph.graph["directed"] = True
    return graph


def _json_default(value: Any) -> Any:
    if isinstance(value, tuple):
        return list(value)
    if hasattr(value, "item"):
        return value.item()
    raise TypeError(f"Không tuần tự hóa được dữ liệu dạng {type(value).__name__}.")
