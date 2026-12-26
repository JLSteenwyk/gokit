"""Reconstruct the statistical family and show a witness path for each source term."""

from __future__ import annotations

import math
from collections import deque
from collections.abc import Iterable
from pathlib import Path
from tempfile import TemporaryDirectory

from gokit.cache.obo_cache import OboCached
from gokit.core.enrichment import inference_labels
from gokit.core.inputs import InputSettings, prepare_inputs
from gokit.io.results import verified_file

_COUNTS = ("study_count", "study_n", "pop_count", "pop_n")
_PROBS = ("p_uncorrected", "p_adjusted")


def select_family(
    rows: Iterable[dict], term: str | None, study_id: str | None
) -> tuple[dict, dict]:
    family = {}
    selected = None
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Expected a gokit result object")
        sid = row.get("study_id", "study")
        if study_id and study_id != sid:
            continue
        if not study_id and family and next(iter(family))[0] != sid:
            raise ValueError("Batch results require --study-id")
        goid = row.get("go_id")
        if not goid:
            raise ValueError("Missing go_id in result")
        if (sid, goid) in family:
            raise ValueError(f"Duplicate result for {sid} and {goid}")
        family[sid, goid] = row
        if term is None or term == goid:
            if selected is not None:
                raise ValueError("Multiple results. Select one with --go-id")
            selected = row
    if selected is None:
        raise ValueError("No result matches the selected study and GO term")
    return selected, family


def describe(row: dict) -> dict:
    info = {k: row.get(k) for k in ("go_id", "namespace", "direction", "study_items", "pop_items")}
    info["study_id"] = row.get("study_id", "study")
    for key in _COUNTS:
        value = row[key]
        if not isinstance(value, (str, int)) or isinstance(value, bool):
            raise ValueError("Result counts must be integers")
        info[key] = int(value)
    hits, n, marked, total = (info[k] for k in _COUNTS)
    table = [[hits, n - hits], [marked - hits, total - n - marked + hits]]
    if min(n, marked, total) <= 0 or min(*table[0], *table[1]) < 0:
        raise ValueError("Infeasible contingency table")
    for key in _PROBS:
        p = float(row[key])
        if not 0 <= p <= 1:
            raise ValueError(f"Invalid probability {key}")
        info[key] = p
    info.update(
        contingency_table=table,
        expected=n * marked / total,
        study_frequency=hits / n,
        population_frequency=marked / total,
        fold_enrichment=(hits * total) / (n * marked),
        method=None,
        alternative=None,
        family_size=None,
        name=None,
        gene_sources=None,
        paths=None,
        verification="row-only",
    )
    return info


def _witness_path(graph: OboCached, source: str, target: str) -> list:
    """Shortest directed path, with lexicographic tie breaking."""
    pending = deque([(source, [])])
    seen = {source}
    while pending:
        term, path = pending.popleft()
        if term == target:
            return path
        for parent in sorted(graph.go_to_parents[term]):
            if parent in seen:
                continue
            seen.add(parent)
            rel = "part_of" if parent in graph.part_of.get(term, ()) else "is_a"
            pending.append((parent, [*path, [term, rel, parent]]))
    raise ValueError(f"No path from {source} to {target}")


def _verify_family(family: dict, computed: list, sid: str, legacy_tsv: bool):
    if len(computed) != len(family):
        raise ValueError("Different family size on replay")
    for result in computed:
        row = family.get((sid, result.go_id))
        if not row:
            raise ValueError(f"Missing result for {result.go_id}")
        for key in (*_COUNTS, *_PROBS, "namespace", "direction"):
            target = getattr(result, key)
            if key in _PROBS:
                if legacy_tsv:
                    target = float(format(target, ".6g"))
                matches = math.isclose(float(row[key]), target, rel_tol=1e-13, abs_tol=0)
            else:
                matches = str(row[key]) == str(target)
            if not matches:
                raise ValueError(f"Replay disagrees for {result.go_id} {key}")


def replay(info: dict, family: dict, metadata: dict, manifest_path: Path, table: Path) -> None:
    sid, term = info["study_id"], info["go_id"]
    config = metadata["settings"]
    settings = InputSettings(**config["inputs"])
    sources = {r["label"]: verified_file(manifest_path.parent, r) for r in metadata["inputs"]}
    # Rebuild independently, without trusting a persisted ontology cache.
    with TemporaryDirectory() as tmp:
        run = prepare_inputs(sources, settings, Path(tmp))
    alternative, label = inference_labels(config["test_direction"])
    if (
        (alternative, label) != (config["alternative"], config["family"])
        or run.id_mode != config["id_mode"]
        or run.diagnostics["association"]["format"] != config["format"]
        or run.graph.meta.data_version != metadata["ontology"]["data_version"]
        or run.graph.meta.format_version != metadata["ontology"]["format_version"]
        or settings.namespace != metadata["namespace"]
        or list(settings.relationships) != metadata["relationships"]
        or set(run.studies) != set(metadata["family_sizes"])
        or len(sources) != len(metadata["inputs"])
        or not 0 <= metadata["alpha"] <= 1
    ):
        raise ValueError("Inconsistent run metadata. Check the manifest against the inputs.")
    computed = run.runner.run_study(
        study_genes=run.studies[sid],
        namespace_filter=settings.namespace,
        method=metadata["method"],
        test_direction=config["test_direction"],
    )
    if len(computed) != info["family_size"]:
        raise ValueError("Incorrect family size in manifest")
    legacy = config["test_direction"].startswith("legacy") and table.suffix == ".tsv"
    _verify_family(family, computed, sid, legacy)
    graph = run.graph
    members = sorted(g for g, terms in run.runner.gene_to_go.items() if term in terms)
    study = sorted(run.studies[sid].intersection(members))
    for label, genes in [("study_items", study), ("pop_items", members)]:
        if info[label] is not None and info[label] != genes:
            raise ValueError(f"Replay disagrees with stored {label}")
        info[label] = genes
    paths = {}
    gene_sources = {}
    for gene in study:
        genes = []
        for direct in sorted(run.direct[gene]):
            if direct == term or (settings.propagate and term in graph.go_to_ancestors[direct]):
                genes.append(direct)
                if direct not in paths:
                    paths[direct] = _witness_path(graph, direct, term)
        gene_sources[gene] = genes
    info.update(
        verification="replayed",
        name=graph.names.get(term),
        gene_sources=gene_sources,
        paths=paths,
        relationships=list(settings.relationships),
        propagate=settings.propagate,
        ontology=metadata["ontology"],
        gokit_version=metadata["gokit_version"],
    )
