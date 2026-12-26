"""Deterministic average-linkage clustering of nonempty study profiles."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import combinations
from math import isclose, isfinite


@dataclass(frozen=True)
class Merge:
    """One internal node. Children refer to leaf or earlier merge indices."""

    left: int
    right: int
    distance: float
    size: int


def average_linkage(
    study_ids: Sequence[str], similarities: Mapping[tuple[str, str], float]
) -> tuple[list[str], list[Merge]]:
    """Return sorted leaves and a merge history from a symmetric, bounded matrix.

    Supply only studies with nonempty term sets and unit self-similarity.
    Each merge minimizes average pairwise dissimilarity (one minus similarity).
    Ties use the smallest original study ID in each cluster. For n sorted
    leaves numbered 0 through n-1, merge i creates node n+i.
    """
    leaves = sorted(study_ids)
    n = len(leaves)
    if len(set(leaves)) != n:
        raise ValueError("Study IDs must be unique")
    for name in leaves:
        if not isclose(similarities.get((name, name), 0), 1.0, rel_tol=1e-14):
            raise ValueError(f"Expected unit self-similarity for {name}")
    sizes = dict.fromkeys(range(n), 1)
    first = {i: i for i in range(n)}
    distances: dict[tuple[int, int], float] = {}
    queue: list[tuple[float, int, int, int, int]] = []
    merges: list[Merge] = []

    def push(i: int, j: int, d: float) -> None:
        # New nodes have larger indices. Store each distance only once.
        distances[i, j] = d
        if first[j] < first[i]:
            i, j = j, i
        heappush(queue, (d, first[i], first[j], i, j))

    for i, j in combinations(range(n), 2):
        a, b = leaves[i], leaves[j]
        score = similarities.get((a, b))
        if (
            score is None
            or not isfinite(score)
            or score != similarities.get((b, a))
            or not 0 <= score <= 1 + 1e-14
        ):
            raise ValueError(f"Expected symmetric similarities in [0, 1] for {a} and {b}")
        push(i, j, max(0.0, 1.0 - score))
    while len(sizes) > 1:
        d, _, _, i, j = heappop(queue)
        if i not in sizes or j not in sizes:
            continue
        left, right = sizes.pop(i), sizes.pop(j)
        new = n + len(merges)
        first[new] = first[i]
        merges.append(Merge(i, j, d, left + right))
        distances.pop((min(i, j), max(i, j)))
        for k in sizes:
            a = distances.pop((min(i, k), max(i, k)))
            b = distances.pop((min(j, k), max(j, k)))
            push(k, new, a + (b - a) * (right / (left + right)))
        sizes[new] = left + right
    return leaves, merges
