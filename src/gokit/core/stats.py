"""Statistical helpers for enrichment analysis."""

from __future__ import annotations

from functools import lru_cache
from math import comb, isfinite


@lru_cache(maxsize=16384)
def _exact(total: int, marked: int, draws: int, hits: int, tail: str) -> float:
    """Sum integer table weights. Canonical margins guarantee support 0..draws.

    Transposition and row/column exchanges are done by fisher_probability.
    Every mass has the same denominator, so probability ties are exact even
    when the individual probabilities cannot be represented as floats.
    """
    if not draws or (tail == "over" and hits == 0) or (tail == "under" and hits == draws):
        return 1.0
    other = total - marked
    denom = comb(total, draws)
    observed = comb(marked, hits) * comb(other, draws - hits)
    if tail == "both" and hits == (draws + 1) * (marked + 1) // (total + 2):
        # One of the modes of this hypergeometric distribution.
        return 1.0
    first = hits if tail == "over" else 0
    last = hits if tail == "under" else draws
    weight = observed if first == hits else comb(other, draws)
    acc = 0
    for k in range(first, last + 1):
        if tail != "both" or weight <= observed:
            acc += weight
        # w(k+1) / w(k) for a draw without replacement.
        if k < last:
            weight = weight * ((marked - k) * (draws - k)) // ((k + 1) * (other - draws + k + 1))
    return acc / denom


def fisher_probability(
    *, pop_n: int, pop_count: int, study_n: int, study_count: int, alternative: str
) -> float:
    """Fixed-margin Fisher test with inclusive tails and probability ordering."""
    total, marked, draws, hits = pop_n, pop_count, study_n, study_count
    if alternative not in {"both", "over", "under"}:
        raise ValueError(f"Unknown Fisher alternative {alternative}")
    if (
        not 0 <= marked <= total
        or not 0 <= draws <= total
        or not max(0, draws + marked - total) <= hits <= min(draws, marked)
    ):
        raise ValueError("Infeasible Fisher table. Check population and study counts.")
    flip = False
    if marked > total - marked:
        marked, hits = total - marked, draws - hits
        flip = True
    if draws > total - draws:
        draws, hits = total - draws, marked - hits
        flip = not flip
    if draws > marked:
        draws, marked = marked, draws
    if flip and alternative != "both":
        alternative = "over" if alternative == "under" else "under"
    return _exact(total, marked, draws, hits, alternative)


def fisher_right_tail(*, pop_n: int, pop_count: int, study_n: int, study_count: int) -> float:
    return fisher_probability(
        pop_n=pop_n,
        pop_count=pop_count,
        study_n=study_n,
        study_count=study_count,
        alternative="over",
    )


def fisher_left_tail(*, pop_n: int, pop_count: int, study_n: int, study_count: int) -> float:
    return fisher_probability(
        pop_n=pop_n,
        pop_count=pop_count,
        study_n=study_n,
        study_count=study_count,
        alternative="under",
    )


def fisher_two_sided(*, pop_n: int, pop_count: int, study_n: int, study_count: int) -> float:
    return fisher_probability(
        pop_n=pop_n,
        pop_count=pop_count,
        study_n=study_n,
        study_count=study_count,
        alternative="both",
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
    if any(not isfinite(p) or p < 0 or p > 1 for p in pvalues):
        raise ValueError("p-values must be finite and in [0, 1]")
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
