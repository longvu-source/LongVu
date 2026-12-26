"""Tính Precision, Recall, F1 và độ chính xác loại hình."""

from typing import Iterable


def safe_ratio(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def precision_recall_f1(
    true_positive: int,
    false_positive: int,
    false_negative: int,
) -> dict[str, float]:
    precision = safe_ratio(true_positive, true_positive + false_positive)
    recall = safe_ratio(true_positive, true_positive + false_negative)
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": precision, "recall": recall, "f1": f1}


def intersection_over_union(
    first: tuple[int, int, int, int],
    second: tuple[int, int, int, int],
) -> float:
    fx, fy, fw, fh = first
    sx, sy, sw, sh = second
    left, top = max(fx, sx), max(fy, sy)
    right, bottom = min(fx + fw, sx + sw), min(fy + fh, sy + sh)
    intersection = max(0, right - left) * max(0, bottom - top)
    union = fw * fh + sw * sh - intersection
    return intersection / union if union else 0.0


def aggregate_scores(scores: Iterable[float]) -> dict[str, float]:
    values = [float(score) for score in scores]
    if not values:
        return {"mean": 0.0, "minimum": 0.0, "maximum": 0.0}
    return {
        "mean": sum(values) / len(values),
        "minimum": min(values),
        "maximum": max(values),
    }
