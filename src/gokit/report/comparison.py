"""Descriptive comparisons. The complete family is always tested first."""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

from gokit.core.clustering import average_linkage
from gokit.core.enrichment import EnrichmentResult
from gokit.core.inputs import PreparedRun
from gokit.core.semantic import StudyTermSet


def write_comparison(
    path: Path, grouped: dict[str, list[EnrichmentResult]], names: dict[str, str], alpha: float
) -> None:
    """Report direction for each significant term. Distinguish untested from retained nulls."""
    studies = list(grouped)
    table = {s: {r.go_id: r for r in rows} for s, rows in grouped.items()}
    significant = {
        r.go_id: r.namespace
        for rows in grouped.values()
        for r in rows
        if r.direction != "equal" and r.p_adjusted <= alpha
    }
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(
            ["GO", "NS", "name", "n_significant", "scope", *[f"study:{s}" for s in studies]]
        )
        for goid, ns in sorted(significant.items()):
            values = []
            for study in studies:
                row = table[study].get(goid)
                if row is None:
                    values.append("NA")
                elif row.direction == "equal" or row.p_adjusted > alpha:
                    values.append(".")
                else:
                    values.append(row.direction)
            n = values.count("over") + values.count("under")
            scope = "unique" if n == 1 else "all" if n == len(studies) else "shared"
            writer.writerow([goid, ns, names.get(goid, ""), n, scope, *values])


def write_identical_groups(
    path: Path, grouped: dict[str, list[EnrichmentResult]], run: PreparedRun
):
    """Collapse only identical member sets within an aspect for display, never inference."""
    namespaces = {r.go_id: r.namespace for rows in grouped.values() for r in rows}
    members = defaultdict(set)
    for gene, terms in run.runner.gene_to_go.items():
        for term in terms:
            if term in namespaces:
                members[term].add(gene)
    groups = defaultdict(list)
    for term, genes in members.items():
        groups[namespaces[term], frozenset(genes)].append(term)
    ancestors = run.graph.go_to_ancestors
    representative = {}
    for terms in groups.values():
        chosen = min(terms, key=lambda t: (-len(ancestors[t]), t))
        for term in terms:
            representative[term] = (chosen, len(terms))
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(["GO", "NS", "name", "representative", "group_size", "pop_count"])
        for term in sorted(members):
            chosen, size = representative[term]
            writer.writerow(
                [
                    term,
                    namespaces[term],
                    run.graph.names.get(term, ""),
                    chosen,
                    size,
                    len(members[term]),
                ]
            )


def write_clusters(path: Path, studies: list[StudyTermSet], scores: dict[tuple[str, str], float]):
    """Write leaves, average-linkage merges and explicit exclusions from clustering."""
    active = [s.study_id for s in studies if s.go_ids]
    leaves, merges = average_linkage(active, scores)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(["type", "node", "study_id", "left", "right", "dissimilarity", "size"])
        for index, name in enumerate(leaves):
            writer.writerow(["leaf", index, name, "", "", "", 1])
        for index, merge in enumerate(merges, len(leaves)):
            writer.writerow(
                ["merge", index, "", merge.left, merge.right, merge.distance, merge.size]
            )
        for name in sorted(s.study_id for s in studies if not s.go_ids):
            writer.writerow(["excluded_empty", "", name, "", "", "", 0])
