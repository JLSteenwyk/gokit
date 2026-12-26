"""Resolve a run and read result rows without executing commands from its metadata."""

from __future__ import annotations

import csv
import json
from collections.abc import Iterator
from pathlib import Path

from gokit.core.manifest import sha256_file


def find_manifest(run: Path) -> Path | None:
    if run.is_file() and run.suffix == ".json":
        return run
    prefix = run
    if run.is_file() and run.suffix in {".tsv", ".jsonl", ".parquet"}:
        prefix = run.parent if run.stem == "all_studies" else run.with_suffix("")
    adjacent = Path(f"{prefix}.manifest.json")
    if adjacent.is_file():
        return adjacent
    if run.is_dir():
        choices = list(run.glob("*.manifest.json"))
        if len(choices) == 1:
            return choices[0]
        if len(choices) > 1:
            raise ValueError("Multiple manifests found. Specify the manifest path.")
    return None


def read_manifest(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version", "1") not in {"1", "2"}:
        raise ValueError(f"Unsupported run manifest {path}")
    return data


def verified_file(base: Path, record: dict) -> Path:
    path = base / record["path"]
    if not path.is_file():
        raise ValueError(f"File unavailable: {path}")
    if sha256_file(path) != record["sha256"]:
        raise ValueError(f"File changed since enrichment: {path}")
    return path


def primary_output(manifest_path: Path, data: dict, formats=("jsonl", "tsv", "parquet")) -> Path:
    if data.get("dry_run"):
        raise ValueError("A dry run has no enrichment results")
    for fmt in formats:
        for record in data.get("outputs", []):
            if record["label"] == f"results:{fmt}":
                return verified_file(manifest_path.parent, record)
    raise ValueError(f"No primary {'/'.join(formats)} output in manifest")


def result_rows(path: Path) -> Iterator[dict]:
    if path.suffix == ".parquet":
        try:
            import pyarrow.parquet as pq
        except ImportError as exc:
            raise ValueError("Install gokit[io] to read Parquet") from exc
        for batch in pq.ParquetFile(path).iter_batches():
            yield from batch.to_pylist()
        return
    with path.open(encoding="utf-8") as handle:
        if path.suffix == ".tsv":
            for row in csv.DictReader(handle, delimiter="\t"):
                row["go_id"] = row.pop("GO")
                row["namespace"] = row.pop("NS")
                yield row
        elif path.suffix == ".json":
            yield json.load(handle)
        else:
            for line in handle:
                if line.strip():
                    yield json.loads(line)
