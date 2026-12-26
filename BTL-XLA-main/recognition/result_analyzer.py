"""Tạo tóm tắt phân tích bằng ngôn ngữ rõ ràng."""

from typing import Any


def analyze_result(
    recognition: dict[str, Any],
    node_count: int,
    edge_count: int,
) -> str:
    validation = recognition.get("validation", {})
    warnings = validation.get("warnings", [])
    lines = [
        f"Trạng thái: {recognition.get('status', 'không xác định')}",
        f"Số node: {node_count}",
        f"Số edge: {edge_count}",
    ]
    best = recognition.get("best_match")
    if best:
        lines.append(
            f"Mẫu tốt nhất: {best['template']} "
            f"(GED={best['ged']:.2f}, tương đồng={best['similarity']:.1f}%)"
        )
    else:
        lines.append("Chưa có mẫu phù hợp.")
    if warnings:
        lines.extend(["Cảnh báo:", *[f"- {warning}" for warning in warnings]])
    else:
        lines.append("Không có cảnh báo cấu trúc.")
    lines.append(
        "Điểm tương đồng không được xem là độ chính xác thực nghiệm."
    )
    return "\n".join(lines)
