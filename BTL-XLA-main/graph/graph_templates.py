"""Nạp, lưu, thêm, sửa, xóa và khôi phục đồ thị mẫu."""

import json
from pathlib import Path
from typing import Any

import networkx as nx


TEMPLATE_FILE = Path(__file__).with_name("templates.json")


def graph_from_template(item: dict[str, Any]) -> nx.DiGraph:
    name = item.get("name")
    nodes = item.get("nodes")
    edges = item.get("edges")
    if not name or not isinstance(nodes, list) or not isinstance(edges, list):
        raise ValueError("Mẫu thiếu tên, danh sách node hoặc danh sách edge.")
    graph = nx.DiGraph()
    for node in nodes:
        if not isinstance(node, dict) or "id" not in node or "shape" not in node:
            raise ValueError("Node mẫu không hợp lệ.")
        graph.add_node(str(node["id"]), shape=node["shape"])
    for edge in edges:
        if not isinstance(edge, list) or len(edge) != 2:
            raise ValueError("Edge mẫu phải có dạng [nguồn, đích].")
        source, target = map(str, edge)
        if source not in graph or target not in graph:
            raise ValueError(f"Cạnh {source}->{target} không hợp lệ trong mẫu {name}.")
        graph.add_edge(source, target)
    graph.graph["name"] = name
    return graph


def load_template_items(path: Path = TEMPLATE_FILE) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, dict) or not isinstance(data.get("templates"), list):
        raise ValueError(f"Định dạng mẫu không hợp lệ: {path}")
    if len(data["templates"]) < 4:
        raise ValueError("Cần tối thiểu 4 mẫu tham chiếu.")
    return data["templates"]


def load_templates(path: Path = TEMPLATE_FILE) -> dict[str, nx.DiGraph]:
    templates: dict[str, nx.DiGraph] = {}
    for item in load_template_items(path):
        templates[str(item["name"])] = graph_from_template(item)
    return templates


def save_template_items(items: list[dict[str, Any]], path: Path = TEMPLATE_FILE) -> None:
    if len(items) < 4:
        raise ValueError("Không được giảm thư viện mẫu xuống dưới 4 mẫu.")
    for item in items:
        graph_from_template(item)
    path.write_text(
        json.dumps(
            {"description": "Thư viện mẫu flowchart có thể mở rộng.", "templates": items},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def add_template(item: dict[str, Any], path: Path = TEMPLATE_FILE) -> list[dict[str, Any]]:
    graph_from_template(item)
    items = load_template_items(path)
    if any(str(existing["name"]) == str(item["name"]) for existing in items):
        raise ValueError(f"Mẫu '{item['name']}' đã tồn tại.")
    items.append(item)
    save_template_items(items, path)
    return items


def update_template(name: str, item: dict[str, Any], path: Path = TEMPLATE_FILE) -> list[dict[str, Any]]:
    graph_from_template(item)
    items = load_template_items(path)
    for index, existing in enumerate(items):
        if str(existing["name"]) == name:
            items[index] = item
            save_template_items(items, path)
            return items
    raise KeyError(f"Không tìm thấy mẫu '{name}'.")


def delete_template(name: str, path: Path = TEMPLATE_FILE) -> list[dict[str, Any]]:
    items = load_template_items(path)
    remaining = [item for item in items if str(item["name"]) != name]
    if len(remaining) == len(items):
        raise KeyError(f"Không tìm thấy mẫu '{name}'.")
    save_template_items(remaining, path)
    return remaining


DEFAULT_TEMPLATE_FILE = TEMPLATE_FILE.with_name("templates.default.json")


def restore_default_templates(path: Path = TEMPLATE_FILE) -> list[dict[str, Any]]:
    """Khôi phục thư viện mặc định từ templates.default.json."""
    if not DEFAULT_TEMPLATE_FILE.exists():
        raise FileNotFoundError(
            f"Không có tệp khôi phục: {DEFAULT_TEMPLATE_FILE}"
        )
    items = load_template_items(DEFAULT_TEMPLATE_FILE)
    save_template_items(items, path)
    return items