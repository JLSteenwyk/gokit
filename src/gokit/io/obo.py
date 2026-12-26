"""Read the GO subset of OBO 1.2 used by enrichment and semantic comparisons."""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

_GO = re.compile(r"GO:[0-9]{7}")
_ASPECTS = {"biological_process", "molecular_function", "cellular_component"}


def relationship_policy(relationships: Iterable[str] = ()) -> tuple[str, ...]:
    selected = set(relationships) or {"is_a"}
    unknown = selected - {"is_a", "part_of"}
    if unknown:
        raise ValueError(f"Unsupported relationships {sorted(unknown)}. Choose is_a or part_of.")
    return tuple(sorted(selected))


@dataclass
class OboMeta:
    format_version: str | None = None
    data_version: str | None = None


@dataclass
class OboGraph:
    meta: OboMeta = field(default_factory=OboMeta)
    go_to_namespace: dict[str, str] = field(default_factory=dict)
    go_to_parents: dict[str, set[str]] = field(default_factory=dict)
    names: dict[str, str] = field(default_factory=dict)
    alt_ids: dict[str, str] = field(default_factory=dict)
    obsolete: set[str] = field(default_factory=set)
    part_of: dict[str, set[str]] = field(default_factory=dict)
    cross_namespace_edges: int = 0


def _stanzas(path: Path, meta: OboMeta) -> Iterator[dict[str, list[str]]]:
    record: dict[str, list[str]] = {}
    stanza = ""
    with path.open(encoding="utf-8-sig") as handle:
        for raw in handle:
            line = raw.strip()
            if not line or line.startswith("!"):
                continue
            if line.startswith("["):
                if stanza == "[Term]":
                    yield record
                stanza = line
                record = {}
                continue
            key, _, value = line.partition(":")
            value = value.strip()
            if not stanza:
                if key == "format-version":
                    meta.format_version = value
                elif key == "data-version":
                    meta.data_version = value
            if stanza == "[Term]" and key in {
                "id",
                "namespace",
                "name",
                "alt_id",
                "is_a",
                "relationship",
                "is_obsolete",
            }:
                record.setdefault(key, []).append(value)
    if stanza == "[Term]":
        yield record


def _identifier(value: str) -> str:
    goid = value.split(" ", 1)[0]
    if not _GO.fullmatch(goid):
        raise ValueError(f"Invalid GO identifier {value!r} in ontology")
    return goid


def read_ontology(path: Path, relationships: Iterable[str] = ()) -> OboGraph:
    policy = relationship_policy(relationships)
    graph = OboGraph()
    for record in _stanzas(path, graph.meta):
        if len(record.get("id", [])) != 1:
            raise ValueError("Each [Term] must have one GO identifier")
        term = _identifier(record["id"][0])
        if term in graph.go_to_namespace or term in graph.obsolete:
            raise ValueError(f"Duplicate GO term {term}")
        aliases = {_identifier(value) for value in record.get("alt_id", ())}
        if "true" in record.get("is_obsolete", ()):
            # A set intersection with a dict can scan every active term even
            # for an empty alias set. Probe only the supplied retired aliases.
            if any(alias in graph.go_to_namespace for alias in aliases):
                raise ValueError(f"Conflicting obsolete alias for {term}")
            graph.obsolete.update(aliases | {term})
            continue
        ns = record.get("namespace", [])
        if len(ns) != 1 or ns[0] not in _ASPECTS:
            raise ValueError(f"Missing or invalid GO namespace for {term}")
        graph.go_to_namespace[term] = ns[0]
        if "name" in record:
            graph.names[term] = record["name"][0]
        for alt in aliases:
            if alt in graph.alt_ids:
                raise ValueError(f"Ambiguous GO alias {alt}")
            graph.alt_ids[alt] = term
        parents = set()
        if "is_a" in policy:
            parents = {_identifier(value) for value in record.get("is_a", ())}
        if "part_of" in policy:
            for relationship in record.get("relationship", ()):
                kind, _, parent = relationship.partition(" ")
                if kind == "part_of":
                    target = _identifier(parent.strip())
                    if target not in parents:
                        graph.part_of.setdefault(term, set()).add(target)
                        parents.add(target)
        graph.go_to_parents[term] = parents
    if graph.alt_ids.keys() & (graph.go_to_namespace.keys() | graph.obsolete):
        raise ValueError("GO alias conflicts with a primary or obsolete identifier")
    for term, parents in graph.go_to_parents.items():
        for parent in parents:
            if parent not in graph.go_to_namespace:
                raise ValueError(f"Missing active GO parent {parent} of {term}")
            if graph.go_to_namespace[term] != graph.go_to_namespace[parent]:
                graph.cross_namespace_edges += 1
    return graph


def read_obo_graph(path: Path) -> tuple[dict[str, str], dict[str, set[str]], OboMeta]:
    graph = read_ontology(path)
    return graph.go_to_namespace, graph.go_to_parents, graph.meta


def read_obo_namespace_map(path: Path) -> tuple[dict[str, str], OboMeta]:
    graph = read_ontology(path)
    return graph.go_to_namespace, graph.meta
