"""A single definition of gene membership for preflight, analysis and replay."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from gokit.cache.obo_cache import OboCached, load_or_build_obo_cache
from gokit.core.enrichment import OraRunner, canonical_namespace
from gokit.core.idnorm import infer_id_mode, normalize_assoc_keys, normalize_gene_set
from gokit.core.propagation import propagate_gene_to_go
from gokit.io.assoc import load_associations
from gokit.io.study import read_genes


@dataclass(frozen=True)
class InputSettings:
    assoc_format: str = "auto"
    assoc_id: str = "default"
    id_type: str = "auto"
    namespace: str = "all"
    relationships: tuple[str, ...] = ("is_a",)
    propagate: bool = True
    include_evidence: tuple[str, ...] = ()
    exclude_evidence: tuple[str, ...] = ()
    strict: bool = False


@dataclass
class PreparedRun:
    graph: OboCached
    runner: OraRunner
    direct: dict[str, set[str]]
    studies: dict[str, set[str]]
    diagnostics: dict
    id_mode: str


def _canonicalize(mapping: dict[str, set[str]], graph: OboCached, pop: set[str]):
    direct = {}
    errors = Counter(aliases=0, unknown=0, obsolete=0)
    for gene in pop.intersection(mapping):
        terms = set()
        for go in mapping[gene]:
            if go in graph.alt_ids:
                errors["aliases"] += 1
                go = graph.alt_ids[go]
            if go in graph.obsolete:
                errors["obsolete"] += 1
            elif go not in graph.go_to_namespace:
                errors["unknown"] += 1
            else:
                terms.add(go)
        if terms:
            direct[gene] = terms
    return direct, errors


def prepare_inputs(
    files: dict[str, Path], settings: InputSettings, cache_dir: Path | None = None
) -> PreparedRun:
    """Use supplied population members as denominators, even those without an annotation."""
    warnings = []
    raw_pop, duplicates = read_genes(files["population"])
    source = load_associations(
        files["association"],
        settings.assoc_format,
        id_style=settings.assoc_id,
        include_evidence=set(settings.include_evidence),
        exclude_evidence=set(settings.exclude_evidence),
    )
    if not source.mapping:
        raise ValueError("No positive associations remain. Check format and evidence filters.")
    mode = settings.id_type
    if mode == "auto":
        mode = infer_id_mode(raw_pop, set(source.mapping))
    population = normalize_gene_set(raw_pop, mode)
    if not population:
        raise ValueError("No population IDs after normalization. Check --id-type.")
    if mode == "str":
        mapping = source.mapping
    else:
        mapping = normalize_assoc_keys(source.mapping, mode)
    graph = load_or_build_obo_cache(files["obo"], cache_dir, relationships=settings.relationships)
    if not graph.go_to_namespace:
        raise ValueError("No active GO terms in OBO file")
    direct, terms = _canonicalize(mapping, graph, population)
    if not direct:
        raise ValueError(
            "No active GO associations for population. Check --id-type, "
            "--assoc-id and ontology release."
        )
    counts = propagate_gene_to_go(direct, graph.go_to_ancestors) if settings.propagate else direct
    runner = OraRunner(
        population_genes=population, gene_to_go=counts, go_to_namespace=graph.go_to_namespace
    )
    eligible = {
        go
        for go in runner.go_to_pop_count
        if settings.namespace == "all"
        or canonical_namespace(graph.go_to_namespace[go]) == settings.namespace
    }
    if not eligible:
        raise ValueError(f"No population terms in namespace {settings.namespace}")
    annotated = {gene for gene, gene_terms in counts.items() if not eligible.isdisjoint(gene_terms)}
    pop_stats = {
        "unique": len(raw_pop),
        "duplicates": duplicates,
        "normalization_loss": len(raw_pop) - len(population),
        "effective": len(population),
        "annotated": len(annotated),
        "eligible_terms": len(eligible),
    }
    assoc_stats = {
        "format": source.format,
        "version": source.version,
        "header": source.metadata,
        "invalid_lines": source.invalid_lines,
        "normalization_loss": len(source.mapping) - len(mapping),
        "mapped_population": len(direct),
        "positive_ids": len(mapping),
        **source.counts,
        **terms,
    }
    if source.ambiguous_local_ids:
        collisions = normalize_gene_set(source.ambiguous_local_ids, mode) & population
        if collisions:
            assoc_stats["ambiguous_local_ids"] = len(collisions)
            assoc_stats["ambiguous_examples"] = sorted(collisions)[:5]
            warnings.append(
                f"association: {len(collisions)} population IDs combine annotations from "
                "multiple databases. Use --assoc-id qualified and matching study and "
                "population IDs, or reconcile the identifiers before analysis."
            )
    for label, stats, keys in [
        ("population", pop_stats, ("duplicates", "normalization_loss")),
        (
            "association",
            assoc_stats,
            ("malformed", "legacy_split", "normalization_loss", "obsolete", "unknown"),
        ),
    ]:
        for key in keys:
            if stats.get(key):
                warnings.append(f"{label}: {stats[key]} {key.replace('_', ' ')}")
    if graph.cross_namespace_edges:
        warnings.append(
            f"ontology: {graph.cross_namespace_edges} cross-namespace edges. "
            "Check that this is the intended GO graph."
        )
    studies = {}
    study_stats = {}
    for label, path in files.items():
        if label != "study" and not label.startswith("study:"):
            continue
        name = label.removeprefix("study:")
        ids, duplicate_count = read_genes(path)
        normalized = normalize_gene_set(ids, mode)
        study = normalized & population
        if not study:
            raise ValueError(f"{name}: no study genes in population. Check gene IDs and --id-type.")
        studies[name] = study
        stats = {
            "unique": len(ids),
            "duplicates": duplicate_count,
            "normalization_loss": len(ids) - len(normalized),
            "outside_population": len(normalized) - len(study),
            "effective": len(study),
            "annotated": len(study & annotated),
        }
        study_stats[name] = stats
        for key in ("duplicates", "normalization_loss", "outside_population"):
            if stats[key]:
                warnings.append(f"{name}: {stats[key]} {key.replace('_', ' ')}")
        if not stats["annotated"]:
            warnings.append(f"{name}: no annotated study genes in selected namespace")
        if study == population:
            warnings.append(f"{name}: study equals population. There is no contrast.")
    if not studies:
        raise ValueError("No study files were provided")
    if settings.strict and warnings:
        raise ValueError("Strict validation failed. " + " | ".join(warnings))
    diagnostics = {
        "id_mode": mode,
        "population": pop_stats,
        "studies": study_stats,
        "association": assoc_stats,
        "cross_namespace_edges": graph.cross_namespace_edges,
        "warnings": warnings,
    }
    return PreparedRun(graph, runner, direct, studies, diagnostics, mode)
