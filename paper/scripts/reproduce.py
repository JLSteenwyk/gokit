"""Rebuild the scientific ledgers in isolation and render the paper from matched results."""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from release import TAG, VERSION, verify_installation, verify_sources
from semantic_check import compare_sweeps

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parents[1]
BENCHMARKS = ROOT / "benchmarks"
RECORDS = BENCHMARKS / "results"
WORK = ROOT / "benchmark_results"
RETAINED = {"profile_workflow.json", "tests.tsv", "performance.tsv", "performance.json"}
PYTHON = sys.executable


def digest(path):
    h = hashlib.sha256()
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rb") as source:
        while block := source.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def verify_transition():
    """Validate retained release results and reconstruct the prior version fields exactly."""
    record = BENCHMARKS / "replication" / TAG / "version_check.tsv"
    with record.open(encoding="utf-8") as f:
        report = list(csv.DictReader(f, delimiter="\t"))
    expected = {p.name for p in RECORDS.iterdir() if p.is_file()} - RETAINED
    if {r["file"] for r in report} != expected or len(report) != len(expected):
        raise ValueError("Release transition inventory differs")
    for item in report:
        path = RECORDS / item["file"]
        current = digest(path)
        if current != item[TAG + "_sha256"]:
            raise ValueError(f"Release observations changed in {path.name}")
        if path.name in {"public.json", "public_replay.json"}:
            change = "software version only"
            label = "gokit" if path.name == "public.json" else "gokit_version"
            key = f'"{label}": "{VERSION}"'
            text = path.read_text()
            if text.count(key) != 1:
                raise ValueError(f"Unexpected version field in {path.name}")
            prior = text.replace(key, f'"{label}": "0.2.0.dev0"')
            previous = hashlib.sha256(prior.encode()).hexdigest()
        else:
            change, previous = "identical", current
        if previous != item["development_sha256"] or item["comparison"] != change:
            raise ValueError(f"Unexpected release change in {path.name}")


def compare(observed, folder):
    """Refuse to replace any study observation if reproduction disagrees."""
    paths = {p.name: p for p in RECORDS.iterdir() if p.is_file()}
    expected = set(paths) - RETAINED
    actual = {p.name for p in observed.iterdir() if p.is_file()}
    if expected != actual:
        raise RuntimeError(f"Differing output file sets: {sorted(expected ^ actual)}")
    changes = compare_sweeps(RECORDS, observed, folder / "reference_drift.tsv")
    auxiliary = {"semantic_seeds.json", "semantic_seeds.tsv"}
    mismatches = []
    identical = 0
    with (folder / "verification.tsv").open("w", encoding="utf-8") as f:
        out = csv.writer(f, delimiter="\t", lineterminator="\n")
        out.writerow(["file", "comparison", "recorded_sha256", "recomputed_sha256"])
        for filename, path in sorted(paths.items()):
            baseline = digest(path)
            value = digest(observed / filename) if filename in expected else ""
            if filename in RETAINED:
                status = "retained measurement"
            elif value == baseline:
                status = "identical"
                identical += 1
            elif filename in auxiliary and changes:
                status = "reference rounding verified"
            else:
                status = "changed"
                mismatches.append(filename)
            out.writerow([filename, status, baseline, value])
    if mismatches:
        raise RuntimeError(f"Inspect differing ledgers before rendering: {mismatches}")
    print(
        f"Verified {len(expected)} scientific ledgers. {identical} exact matches "
        f"(decompressed for gzip). {changes} auxiliary Wang reference values changed.",
        flush=True,
    )


def run(script, *args):
    print("+", script.relative_to(ROOT), *args, flush=True)
    subprocess.run([PYTHON, script, *args], cwd=ROOT, check=True)


def run_analyses(folder, offline, remeasure):
    isolated = folder / "results"
    isolated.mkdir()
    os.environ.update(
        {
            "GOKIT_BENCH_WORK": str(folder),
            "GOKIT_BENCH_RESULTS": str(isolated),
            "GOKIT_DOWNLOADS": str(
                Path(os.environ.get("GOKIT_DOWNLOADS", WORK / "downloads")).resolve()
            ),
        }
    )
    run(BENCHMARKS / "validate_numeric.py", "--out", isolated)
    run(BENCHMARKS / "validate_semantic.py", "--out", isolated)
    run(BENCHMARKS / "validate_clusters.py")
    run(BENCHMARKS / "validate_readers.py", *(["--offline"] if offline else []))
    run(BENCHMARKS / "prepare_public.py", *(["--offline"] if offline else []))
    for script in (
        "run_public",
        "coverage_sensitivity",
        "validate_replay",
        "audit_exact",
        "simulate",
    ):
        run(BENCHMARKS / f"{script}.py")
    compare(isolated, folder)
    if remeasure:
        run(BENCHMARKS / "run_performance.py", "--out", folder / "timings")
        print("Separate, machine-specific measurements are under", folder / "timings")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--render-only", action="store_true", help="use the recorded per-row data")
    modes.add_argument(
        "--analysis-only", action="store_true", help="skip figure and document export"
    )
    parser.add_argument(
        "--offline", action="store_true", help="require cached data and TeX resources"
    )
    parser.add_argument(
        "--remeasure",
        action="store_true",
        help="also time fresh runs, preserving the original measurements",
    )
    options = parser.parse_args()
    verify_sources()
    verify_installation()
    verify_transition()
    if options.render_only and options.remeasure:
        parser.error("remeasurement requires the regenerated inputs")
    executables = []
    if not options.render_only:
        executables.append("Rscript")
    if not options.analysis_only:
        executables.extend(["pandoc", "tectonic"])
    for exe in executables:
        if not shutil.which(exe):
            parser.error(f"Missing {exe}. See paper/README.md for requirements")
    for key in (
        "OPENBLAS_NUM_THREADS",
        "OMP_NUM_THREADS",
        "MKL_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
    ):
        os.environ[key] = "1"
    os.environ.update(PYTHONHASHSEED="437", MPLBACKEND="Agg", SOURCE_DATE_EPOCH="1798243200")
    WORK.mkdir(exist_ok=True)
    if not options.render_only:
        folder = Path(tempfile.mkdtemp(dir=WORK, prefix="reproduction-"))
        print("Scratch and comparison records:", folder, flush=True)
        run_analyses(folder, options.offline, options.remeasure)
    if options.analysis_only:
        run(SCRIPTS / "evidence.py")
        run(SCRIPTS / "verify_references.py", "--bib-only")
    else:
        run(SCRIPTS / "render.py", *(["--offline"] if options.offline else []))
        run(SCRIPTS / "supplement.py", *(["--offline"] if options.offline else []))
        run(SCRIPTS / "check_exports.py")
    run(SCRIPTS / "workbook.py")
    if not options.render_only:
        subprocess.run(
            [
                "Rscript",
                "--vanilla",
                BENCHMARKS / "check_simulation.R",
                folder / "results" / "simulation.tsv.gz",
                ROOT / "paper/tables",
            ],
            cwd=ROOT,
            check=True,
        )
    print("Completed all requested checks.")


if __name__ == "__main__":
    main()
