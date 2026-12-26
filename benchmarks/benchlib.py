"""Shared benchmark paths and stable serialization. Resolve paths from the checkout."""

from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import os
from collections.abc import Iterable
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "benchmarks"
WORK = Path(os.environ.get("GOKIT_BENCH_WORK", ROOT / "benchmark_results")).resolve()
RESULTS = Path(os.environ.get("GOKIT_BENCH_RESULTS", BASE / "results")).resolve()
DOWNLOADS = Path(os.environ.get("GOKIT_DOWNLOADS", WORK / "downloads")).resolve()
PUBLIC = WORK / "public"
GO = PUBLIC / "go-2025-07-22.obo"
PACKAGES = {"plant": "org.At.tair.db", "fly": "org.Dm.eg.db", "yeast": "org.Sc.sgd.db"}
SOURCE = json.loads((BASE / "sources.json").read_text())
ALPHA = 0.05


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def save_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, sort_keys=True, indent=2, allow_nan=False) + "\n")


@contextmanager
def table(path: Path, fields: Iterable[str]):
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("wb") as target:
        binary = target
        if path.suffix == ".gz":
            binary = gzip.GzipFile(filename="", mode="wb", fileobj=target, mtime=0)
        with io.TextIOWrapper(binary, encoding="utf-8", newline="") as output:
            writer = csv.writer(output, delimiter="\t", lineterminator="\n")
            writer.writerow(fields)
            yield writer


def read_table(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", newline="") as handle:
        yield from csv.DictReader(handle, delimiter="\t")


def single_thread(seed=437):
    return {
        **os.environ,
        "OPENBLAS_NUM_THREADS": "1",
        "OMP_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
        "NUMEXPR_NUM_THREADS": "1",
        "MPLBACKEND": "Agg",
        "PYTHONHASHSEED": str(seed),
    }
