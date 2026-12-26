"""Core enrichment engine for ORA."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass

from gokit.core.stats import adjust_pvalues, fisher_probability

TEST_DIRECTIONS = ("both", "two-sided", "over", "under", "legacy", "legacy-over")


def inference_labels(direction: str) -> tuple[str, str]:
    """Canonical test and family names, shared by the manifest and replay."""
    if direction not in TEST_DIRECTIONS:
        raise ValueError(f"Unknown test direction {direction}")
    alternative = {"both": "two-sided", "legacy": "selected-tail", "legacy-over": "over"}.get(
        direction, direction
    )
    return alternative, ("study_hits" if direction == "legacy-over" else "population_terms")


@dataclass
class EnrichmentResult:
    go_id: str
    namespace: str
    direction: str
    study_count: int
    study_n: int
    pop_count: int
    pop_n: int
    p_uncorrected: float
    p_adjusted: float
    study_items: set[str] | None = None
    pop_items: set[str] | None = None


_NS_MAP = {
    "biological_process": "BP",
    "molecular_function": "MF",
    "cellular_component": "CC",
}


def canonical_namespace(ns: str | None) -> str:
    if ns is None:
        return "NA"
    return _NS_MAP.get(ns, ns)


class OraRunner:
    """Reusable ORA runner that caches population term counts."""

    def __init__(
        self,
        *,
        population_genes: set[str],
        gene_to_go: dict[str, set[str]],
        go_to_namespace: dict[str, str],
    ) -> None:
        self.population_genes = set(population_genes)
        self.gene_to_go = gene_to_go
        self.go_to_namespace = go_to_namespace
        self.go_to_pop_count = self._build_go_to_pop_count()

    def _build_go_to_pop_count(self) -> dict[str, int]:
        counts: Counter[str] = Counter()
        for gene in self.population_genes:
            counts.update(self.gene_to_go.get(gene, ()))
        return dict(counts)

    def run_study(
        self,
        *,
        study_genes: set[str],
        namespace_filter: str,
        method: str = "fdr_bh",
        test_direction: str = "both",
        store_items: bool = False,
    ) -> list[EnrichmentResult]:
        if test_direction not in TEST_DIRECTIONS:
            raise ValueError(f"Unsupported test_direction: {test_direction}")
        study = study_genes.intersection(self.population_genes)
        if not study:
            raise ValueError("Study and population have no genes in common")
        pop_n, study_n = len(self.population_genes), len(study)
        counts: Counter[str] = Counter()
        study_items: dict[str, set[str]] = defaultdict(set)
        pop_items: dict[str, set[str]] = defaultdict(set)
        for gene in study:
            counts.update(self.gene_to_go.get(gene, ()))
        if store_items:
            for gene in self.population_genes:
                for term in self.gene_to_go.get(gene, ()):
                    pop_items[term].add(gene)
                    if gene in study:
                        study_items[term].add(gene)

        results = []
        for term, pop_count in self.go_to_pop_count.items():
            namespace = canonical_namespace(self.go_to_namespace.get(term))
            if namespace_filter != "all" and namespace != namespace_filter:
                continue
            hits = counts[term]
            difference = hits * pop_n - study_n * pop_count
            direction = "over" if difference > 0 else "under" if difference < 0 else "equal"
            alternative = test_direction
            if test_direction == "two-sided":
                alternative = "both"
            elif test_direction == "legacy":
                alternative = direction = "over" if difference >= 0 else "under"
            elif test_direction == "legacy-over":
                if not hits:
                    continue
                alternative = direction = "over"
            p = fisher_probability(
                pop_n=pop_n,
                pop_count=pop_count,
                study_n=study_n,
                study_count=hits,
                alternative=alternative,
            )
            results.append(
                EnrichmentResult(
                    go_id=term,
                    namespace=namespace,
                    direction=direction,
                    study_count=hits,
                    study_n=study_n,
                    pop_count=pop_count,
                    pop_n=pop_n,
                    p_uncorrected=p,
                    p_adjusted=1.0,
                    study_items=study_items[term] if store_items else None,
                    pop_items=pop_items[term] if store_items else None,
                )
            )
        adjusted = adjust_pvalues([row.p_uncorrected for row in results], method)
        for row, value in zip(results, adjusted, strict=True):
            row.p_adjusted = value
        results.sort(key=lambda r: (r.p_adjusted, r.p_uncorrected, r.direction, r.go_id))
        return results


def run_ora(
    *,
    study_genes: set[str],
    population_genes: set[str],
    gene_to_go: dict[str, set[str]],
    go_to_namespace: dict[str, str],
    namespace_filter: str,
    method: str = "fdr_bh",
    test_direction: str = "both",
    store_items: bool = False,
) -> list[EnrichmentResult]:
    """Convenience wrapper for one-off runs."""
    runner = OraRunner(
        population_genes=population_genes,
        gene_to_go=gene_to_go,
        go_to_namespace=go_to_namespace,
    )
    return runner.run_study(
        study_genes=study_genes,
        namespace_filter=namespace_filter,
        method=method,
        test_direction=test_direction,
        store_items=store_items,
    )
