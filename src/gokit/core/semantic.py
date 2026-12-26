"""Cross-study semantic similarity helpers."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from math import fsum, log

SemanticMetric = str


@dataclass
class StudyTermSet:
    study_id: str
    go_ids: set[str]


def _expanded_terms(go_ids: set[str], go_to_ancestors: dict[str, set[str]]) -> set[str]:
    expanded = set(go_ids)
    for goid in go_ids:
        expanded.update(go_to_ancestors.get(goid, set()))
    return expanded


@dataclass
class PairwiseSemanticSummary:
    study_a: str
    study_b: str
    raw_a_terms: int
    raw_b_terms: int
    raw_overlap_terms: int
    raw_union_terms: int
    expanded_a_terms: int
    expanded_b_terms: int
    expanded_overlap_terms: int
    expanded_union_terms: int
    similarity_score: float


def jaccard(a: set[str], b: set[str]) -> float:
    """Empty sets provide no similarity evidence, including two empty sets."""
    common = len(a & b)
    return common / (len(a) + len(b) - common) if common else 0.0


def _wang_sv(
    term: str, parents: dict[str, set[str]], part_of: dict[str, set[str]]
) -> dict[str, float]:
    """For each ancestor keep the largest product of weights over directed paths."""
    profile = {term: 1.0}
    stack = [term]
    while stack:
        current = stack.pop()
        for parent in parents.get(current, ()):
            weight = 0.6 if parent in part_of.get(current, ()) else 0.8
            candidate = profile[current] * weight
            if candidate > profile.get(parent, 0):
                profile[parent] = candidate
                stack.append(parent)
    return profile


def _term_scorer(metric, terms, ancestors, counts, total, parents, part_of):
    if metric == "wang":
        if parents is None:
            raise ValueError("wang requires go_to_parents")
        profiles = {t: _wang_sv(t, parents, part_of) for t in terms}
        sums = {t: fsum(vals.values()) for t, vals in profiles.items()}

        def wang(a, b):
            pa, pb = profiles[a], profiles[b]
            numerator = fsum(pa[x] + pb[x] for x in pa.keys() & pb.keys())
            return numerator / (sums[a] + sums[b])

        return wang
    if metric not in {"resnik", "lin"}:
        raise ValueError(f"Unsupported semantic metric: {metric}")
    if counts is None or total is None or total <= 0:
        raise ValueError(f"{metric} requires propagated counts and positive population size")
    closure = {t: ancestors.get(t, set()) | {t} for t in terms}
    ic = {}
    for t, nodes in closure.items():
        for node in nodes:
            count = counts.get(node, 0)
            if not 0 < counts.get(t, 0) <= count <= total:
                raise ValueError(f"Invalid propagated counts for {t} and ancestor {node}")
            ic[node] = log(total / count)

    def info(a, b):
        common = closure[a] & closure[b]
        mica = max((ic[x] for x in common), default=0.0)
        if metric == "resnik":
            return mica
        denom = ic[a] + ic[b]
        return 2 * mica / denom if denom else float(a == b)

    return info


def _best_matches(left: set[str], right: set[str], score):
    """Pooled row/column maxima. Keep the first lexical target on a tie."""
    if not left or not right:
        return 0.0, [], []
    a_terms, b_terms = sorted(left), sorted(right)
    best_a = {a: ("", -1.0) for a in a_terms}
    best_b = {b: ("", -1.0) for b in b_terms}
    # Matching a term to itself maximizes all three measures for valid frequencies.
    if left == right:
        pairs = [(a, a, score(a, a)) for a in a_terms]
        return fsum(v for _, _, v in pairs) / len(pairs), pairs, pairs
    for a in a_terms:
        for b in b_terms:
            v = score(a, b)
            if v > best_a[a][1]:
                best_a[a] = (b, v)
            if v > best_b[b][1]:
                best_b[b] = (a, v)
    ab = [(a, b, v) for a, (b, v) in best_a.items()]
    ba = [(b, a, v) for b, (a, v) in best_b.items()]
    pooled = fsum(v for _, _, v in ab + ba) / (len(ab) + len(ba))
    return pooled, ab, ba


def pairwise_semantic_similarity(
    studies: list[StudyTermSet],
    go_to_ancestors: dict[str, set[str]],
    *,
    metric: SemanticMetric = "jaccard",
    go_to_pop_count: dict[str, int] | None = None,
    pop_n: int | None = None,
    go_to_parents: dict[str, set[str]] | None = None,
    part_of: dict[str, set[str]] | None = None,
    top_k: int = 5,
) -> tuple[dict[tuple[str, str], float], dict[tuple[str, str], list[tuple[str, str, float]]]]:
    """Ancestor Jaccard or best-match aggregation of the actual input terms."""
    ids = [s.study_id for s in studies]
    if len(set(ids)) != len(ids):
        raise ValueError("Study IDs must be unique")
    if top_k < 0:
        raise ValueError("top_k must be nonnegative")
    metric = metric.lower()
    by_id = {s.study_id: s.go_ids for s in studies}
    if metric == "jaccard":
        expanded = {sid: _expanded_terms(terms, go_to_ancestors) for sid, terms in by_id.items()}
    else:
        terms = set().union(*by_id.values())
        score = lru_cache(maxsize=32768)(
            _term_scorer(
                metric, terms, go_to_ancestors, go_to_pop_count, pop_n, go_to_parents, part_of or {}
            )
        )

    def top(pairs):
        return sorted(pairs, key=lambda row: (-row[2], row[0], row[1]))[:top_k]

    sim = {}
    top_pairs = {}
    for i, left in enumerate(ids):
        for right in ids[i:]:
            if metric == "jaccard":
                value = jaccard(expanded[left], expanded[right])
                ab, ba = [], []
            else:
                value, ab, ba = _best_matches(by_id[left], by_id[right], score)
            sim[left, right] = sim[right, left] = value
            top_pairs[left, right] = top(ab)
            top_pairs[right, left] = top(ba)
    return sim, top_pairs


def pairwise_semantic_summary(
    studies: list[StudyTermSet],
    go_to_ancestors: dict[str, set[str]],
    pairwise_scores: dict[tuple[str, str], float],
) -> list[PairwiseSemanticSummary]:
    raw = {s.study_id: set(s.go_ids) for s in studies}
    expanded = {s.study_id: _expanded_terms(s.go_ids, go_to_ancestors) for s in studies}

    out: list[PairwiseSemanticSummary] = []
    ids = [s.study_id for s in studies]
    for i, ida in enumerate(ids):
        for j, idb in enumerate(ids):
            if j < i:
                continue
            raw_a = raw[ida]
            raw_b = raw[idb]
            exp_a = expanded[ida]
            exp_b = expanded[idb]
            out.append(
                PairwiseSemanticSummary(
                    study_a=ida,
                    study_b=idb,
                    raw_a_terms=len(raw_a),
                    raw_b_terms=len(raw_b),
                    raw_overlap_terms=len(raw_a.intersection(raw_b)),
                    raw_union_terms=len(raw_a.union(raw_b)),
                    expanded_a_terms=len(exp_a),
                    expanded_b_terms=len(exp_b),
                    expanded_overlap_terms=len(exp_a.intersection(exp_b)),
                    expanded_union_terms=len(exp_a.union(exp_b)),
                    similarity_score=pairwise_scores.get((ida, idb), 0.0),
                )
            )
    return out
