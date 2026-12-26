"""Content- and policy-addressed GO graph cache with cycle detection."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

from gokit.core.manifest import sha256_file
from gokit.io.obo import OboGraph, OboMeta, read_ontology, relationship_policy

_SCHEMA = 3


@dataclass(kw_only=True)
class OboCached(OboGraph):
    go_to_ancestors: dict[str, set[str]]
    cache_hit: bool
    cache_path: Path


def default_cache_dir() -> Path:
    return Path.home() / ".cache" / "gokit"


def _compute_ancestors(go_to_parents: dict[str, set[str]]) -> dict[str, set[str]]:
    ancestors: dict[str, set[str]] = {}
    try:
        for term in TopologicalSorter(go_to_parents).static_order():
            closure = set(go_to_parents[term])
            for parent in go_to_parents[term]:
                closure.update(ancestors[parent])
            ancestors[term] = closure
    except CycleError as exc:
        raise ValueError("Cycle in selected ontology graph: " + " -> ".join(exc.args[1])) from exc
    return ancestors


def _read(path: Path, key: str) -> OboCached:
    with path.open("rb") as handle:
        checksum = handle.read(32)
        encoded = handle.read()
    if hashlib.sha256(encoded).digest() != checksum:
        raise ValueError("Damaged ontology cache")
    payload = json.loads(encoded)
    del encoded
    if payload["key"] != key:
        raise ValueError("Unexpected cache key")
    fields = payload["graph"]
    fields["meta"] = OboMeta(**fields["meta"])
    fields["obsolete"] = set(fields["obsolete"])
    # JSON arrays can contain hundreds of thousands of duplicate ID strings.
    # Reuse the primary keys and reject dangling references while decoding.
    ids = {t: t for t in fields["go_to_namespace"]}
    for name in ("go_to_parents", "go_to_ancestors", "part_of"):
        fields[name] = {
            ids[t]: set(map(ids.__getitem__, nodes)) for t, nodes in fields[name].items()
        }
    if fields["go_to_ancestors"].keys() != fields["go_to_namespace"].keys():
        raise ValueError("Incomplete cache")
    return OboCached(**fields, cache_hit=True, cache_path=path)


def _write(path: Path, key: str, graph: OboGraph, ancestors: dict[str, set[str]]) -> None:
    data = {**vars(graph), "meta": asdict(graph.meta), "go_to_ancestors": ancestors}
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(
        {"key": key, "graph": data}, default=sorted, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    with tempfile.NamedTemporaryFile("wb", dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            handle.write(hashlib.sha256(encoded).digest())
            handle.write(encoded)
            handle.close()
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def load_or_build_obo_cache(
    obo_path: Path, cache_dir: Path | None = None, *, relationships: Iterable[str] = ()
) -> OboCached:
    policy = relationship_policy(relationships)
    key = f"v{_SCHEMA}-{sha256_file(obo_path)}-{'-'.join(policy)}"
    path = (cache_dir or default_cache_dir()) / "obo" / f"{key}.gocache"
    if path.is_file():
        try:
            return _read(path, key)
        except (KeyError, TypeError, ValueError, AttributeError):
            # Interrupted writes and older/damaged data can be regenerated from the OBO.
            pass
    graph = read_ontology(obo_path, policy)
    ancestors = _compute_ancestors(graph.go_to_parents)
    _write(path, key, graph, ancestors)
    return OboCached(**vars(graph), go_to_ancestors=ancestors, cache_hit=False, cache_path=path)
