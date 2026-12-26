"""Statistical helpers for enrichment analysis."""

from __future__ import annotations

from functools import lru_cache
from math import comb


@lru_cache(maxsize=32)
def _study_draws(pop_n: int, study_n: int) -> int:
    """Number of possible studies. One value serves every term in a study."""
    return comb(pop_n, study_n)


def _hypergeom_sum(*, pop_n: int, pop_count: int, study_n: int, first_k: int, last_k: int) -> float:
    """Add the probabilities of first_k to last_k annotated study genes, in that order.

    Exact integers give each probability, and each one is derived from the one before it.
    This is much cheaper than new binomial coefficients and gives the same floats.
    """
    draws = _study_draws(pop_n, study_n)
    if draws == 0:
        return 0.0

    other_n = pop_n - pop_count
    # Fewer annotated genes than this are impossible and have probability 0.
    first_k = max(first_k, study_n - other_n)
    ways = comb(pop_count, first_k) * comb(other_n, study_n - first_k)
    total = 0.0
    for k in range(first_k, last_k + 1):
        prob = ways / draws
        up = (pop_count - k) * (study_n - k)
        down = (k + 1) * (other_n - study_n + k + 1)
        # Past the peak the terms only shrink, so once one is lost to rounding, all are.
        if up <= down and total + prob == total:
            break
        total += prob
        ways = ways * up // down
    return min(max(total, 0.0), 1.0)


# Many GO terms in a study share the same counts, so both tails keep recent results.
@lru_cache(maxsize=65536)
def fisher_right_tail(*, pop_n: int, pop_count: int, study_n: int, study_count: int) -> float:
    if pop_n <= 0 or study_n <= 0:
        return 1.0
    if pop_count <= 0 or study_count <= 0:
        return 1.0

    max_k = min(pop_count, study_n)
    if study_count > max_k:
        return 1.0

    return _hypergeom_sum(
        pop_n=pop_n, pop_count=pop_count, study_n=study_n, first_k=study_count, last_k=max_k
    )


@lru_cache(maxsize=65536)
def fisher_left_tail(*, pop_n: int, pop_count: int, study_n: int, study_count: int) -> float:
    if pop_n <= 0 or study_n <= 0:
        return 1.0
    if pop_count <= 0:
        return 1.0

    min_k = max(0, study_n - (pop_n - pop_count))
    max_k = min(pop_count, study_n)
    if study_count < min_k:
        return 0.0
    if study_count >= max_k:
        return 1.0

    return _hypergeom_sum(
        pop_n=pop_n, pop_count=pop_count, study_n=study_n, first_k=min_k, last_k=study_count
    )


def bh_adjust(pvalues: list[float]) -> list[float]:
    m = len(pvalues)
    if m == 0:
        return []

    ranked = sorted(enumerate(pvalues), key=lambda x: x[1])
    adjusted = [1.0] * m
    running_min = 1.0

    for rank in range(m, 0, -1):
        idx, pval = ranked[rank - 1]
        raw = (pval * m) / rank
        running_min = min(running_min, raw)
        adjusted[idx] = min(max(running_min, 0.0), 1.0)

    return adjusted


def _clip01(p: float) -> float:
    return min(max(p, 0.0), 1.0)


def bonferroni_adjust(pvalues: list[float]) -> list[float]:
    m = len(pvalues)
    if m == 0:
        return []
    return [_clip01(p * m) for p in pvalues]


def holm_adjust(pvalues: list[float]) -> list[float]:
    m = len(pvalues)
    if m == 0:
        return []

    ranked = sorted(enumerate(pvalues), key=lambda x: x[1])
    adjusted = [1.0] * m
    running_max = 0.0
    for rank, (idx, pval) in enumerate(ranked, start=1):
        raw = (m - rank + 1) * pval
        running_max = max(running_max, raw)
        adjusted[idx] = _clip01(running_max)
    return adjusted


def by_adjust(pvalues: list[float]) -> list[float]:
    m = len(pvalues)
    if m == 0:
        return []
    c_m = sum(1.0 / k for k in range(1, m + 1))
    ranked = sorted(enumerate(pvalues), key=lambda x: x[1])
    adjusted = [1.0] * m
    running_min = 1.0
    for rank in range(m, 0, -1):
        idx, pval = ranked[rank - 1]
        raw = (pval * m * c_m) / rank
        running_min = min(running_min, raw)
        adjusted[idx] = _clip01(running_min)
    return adjusted


def adjust_pvalues(pvalues: list[float], method: str) -> list[float]:
    m = method.lower()
    if m == "fdr_bh":
        return bh_adjust(pvalues)
    if m == "fdr_by":
        return by_adjust(pvalues)
    if m == "bonferroni":
        return bonferroni_adjust(pvalues)
    if m == "holm":
        return holm_adjust(pvalues)
    if m in {"none", "raw"}:
        return [_clip01(p) for p in pvalues]
    raise ValueError(f"Unsupported multiple-testing method: {method}")
