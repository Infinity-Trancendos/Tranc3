"""Pure aggregation rules over equal-length update vectors."""

from __future__ import annotations

import math
import statistics
from typing import Callable, Sequence

Vector = list[float]


def clip_l2(vector: Sequence[float], max_norm: float) -> Vector:
    """Scale the vector down so that its length is at most ``max_norm``."""
    norm = math.hypot(*vector)
    if norm <= max_norm:
        return list(vector)
    return [value * (max_norm / norm) for value in vector]


def weighted_mean(vectors: Sequence[Vector], weights: Sequence[float], trim: float) -> Vector:
    """FedAvg. Fast, but one hostile update moves every coordinate."""
    total = sum(weights)
    return [
        sum(v * w for v, w in zip(column, weights, strict=True)) / total
        for column in zip(*vectors, strict=True)
    ]


def median(vectors: Sequence[Vector], weights: Sequence[float], trim: float) -> Vector:
    """Coordinate-wise median. Ignores weights; tolerates a hostile minority."""
    return [statistics.median(column) for column in zip(*vectors, strict=True)]


def trimmed_mean(vectors: Sequence[Vector], weights: Sequence[float], trim: float) -> Vector:
    """Drop the ``trim`` share of highest and lowest values per coordinate, then average."""
    drop = math.ceil(len(vectors) * trim)
    if len(vectors) >= 3:  # keep at least one value, however the share rounds
        drop = min(drop, (len(vectors) - 1) // 2)
    if 2 * drop >= len(vectors):
        raise ValueError("trim removes every update")
    return [
        statistics.fmean(sorted(column)[drop : len(column) - drop])
        for column in zip(*vectors, strict=True)
    ]


METHODS: dict[str, Callable[[Sequence[Vector], Sequence[float], float], Vector]] = {
    "mean": weighted_mean,
    "median": median,
    "trimmed_mean": trimmed_mean,
}
