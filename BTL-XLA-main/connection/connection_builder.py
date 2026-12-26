"""Xây dựng cạnh có hướng với trạng thái tin cậy."""

from typing import Any


def build_connection(
    source: str,
    target: str,
    direction: str,
    method: str,
    length: float | None = None,
    arrow_detected: bool = False,
) -> dict[str, Any]:
    """Tạo cạnh; hướng không xác định được giữ thay vì suy đoán sai."""
    confidence = 0.95 if method == "geometric-axis" else 0.75
    if arrow_detected:
        confidence = min(1.0, confidence + 0.10)
    if direction == "không xác định":
        confidence *= 0.5
    return {
        "source": source,
        "target": target,
        "direction": direction,
        "method": method,
        "length": round(length, 2) if length is not None else None,
        "arrow_detected": bool(arrow_detected),
        "confidence": round(confidence, 3),
    }
