"""Statistical helpers for enrichment analysis."""

from __future__ import annotations

from functools import lru_cache
from math import comb, isfinite
from operator import index


@lru_cache(maxsize=128)
def _denominator(total: int, draws: int) -> int:
    return comb(total, draws)


@lru_cache(maxsize=16384)
def _exact(total: int, marked: int, draws: int, hits: int, tail: str) -> float:
    """Sum integer table weights. Canonical margins guarantee support 0..draws.

    Rows, columns and transposition are handled by fisher_probability. Each
    weight has the same denominator. The weights increase to the mode(s)
    then decrease, so the strictly more probable outcomes form an interval.
    For a two-sided test, walk into that interval from the observation and
    stop on the first equal or smaller weight. Subtract *as integers* before
    dividing. This avoids floating-point cancellation even for extreme tails.
    """
    if not draws or (tail == "over" and hits == 0) or (tail == "under" and hits == draws):
        return 1.0
    both = tail == "both"
    mode = ((draws + 1) * (marked + 1)) // (total + 2)
    if both and hits == mode:
        return 1.0
    other = total - marked
    # Avoid retaining very large integers when study sizes are exceptional.
    denom = _denominator(total, draws) if draws <= 16384 else comb(total, draws)
    observed = weight = comb(marked, hits) * comb(other, draws - hits)
    # For one-sided tests choose the shorter tail, inclusive if it is the
    # requested one. Otherwise subtract the strict opposite tail.
    forward = hits < mode if both else hits * 2 >= draws
    complement = both or (tail == "over") != forward
    acc = 0 if complement else observed
    if forward:
        for k in range(hits, draws):
            weight = weight * ((marked - k) * (draws - k)) // ((k + 1) * (other - draws + k + 1))
            if both and weight <= observed:
                break
            acc += weight
    else:
        for k in range(hits, 0, -1):
            weight = weight * (k * (other - draws + k)) // ((marked - k + 1) * (draws - k + 1))
            if both and weight <= observed:
                break
            acc += weight
    return (denom - acc if complement else acc) / denom


def fisher_probability(
    *, pop_n: int, pop_count: int, study_n: int, study_count: int, alternative: str
) -> float:
    """Fixed-margin Fisher test with inclusive tails and probability ordering.

    Counts must implement the integer index protocol. Convert them to Python
    integers before any arithmetic to avoid overflow with fixed-width types.
    """
    total, marked = index(pop_n), index(pop_count)
    draws, hits = index(study_n), index(study_count)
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
        raw = (float(pval) * m) / rank
        running_min = min(running_min, raw)
        adjusted[idx] = min(max(running_min, 0.0), 1.0)

    return adjusted


def _clip01(p: float) -> float:
    return min(max(p, 0.0), 1.0)


def bonferroni_adjust(pvalues: list[float]) -> list[float]:
    m = len(pvalues)
    if m == 0:
        return []
    return [_clip01(float(p) * m) for p in pvalues]


def holm_adjust(pvalues: list[float]) -> list[float]:
    m = len(pvalues)
    if m == 0:
        return []

    ranked = sorted(enumerate(pvalues), key=lambda x: x[1])
    adjusted = [1.0] * m
    running_max = 0.0
    for rank, (idx, pval) in enumerate(ranked, start=1):
        raw = (m - rank + 1) * float(pval)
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
        raw = (float(pval) * m * c_m) / rank
        running_min = min(running_min, raw)
        adjusted[idx] = _clip01(running_min)
    return adjusted


def adjust_pvalues(pvalues: list[float], method: str) -> list[float]:
    """Adjust finite probabilities using binary64 arithmetic.

    Conversion precedes multiplication so fixed-width scalars cannot narrow
    intermediate products. Input precision already lost cannot be recovered.
    """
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
        return [float(p) for p in pvalues]
    raise ValueError(f"Unsupported multiple-testing method: {method}")
