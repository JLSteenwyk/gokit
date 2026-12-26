"""Exercise installed development environments with isolated temps and reviewable results."""

from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "benchmark_results" / "tests"
CRITICAL = [
    "core/stats",
    "core/enrichment",
    "core/semantic",
    "core/clustering",
    "io/assoc",
    "io/obo",
    "io/study",
]
HEADER = ["python", "pytest", "pyarrow", "passed", "skipped", "total_pct", *CRITICAL]


def test(executable):
    python = Path(executable).absolute()
    versions = json.loads(
        subprocess.check_output(
            [
                python,
                "-c",
                "import json,platform; from importlib.metadata import version; "
                "print(json.dumps([platform.python_version(),version('pytest'),version('pyarrow')]))",
            ]
        )
    )
    target = OUT / versions[0]
    target.mkdir(parents=True, exist_ok=True)
    env = {
        **os.environ,
        "PATH": str(python.parent) + os.pathsep + os.environ["PATH"],
        "COVERAGE_FILE": str(target / "coverage"),
        "MPLCONFIGDIR": str(target / "mpl"),
        "OPENBLAS_NUM_THREADS": "1",
        "OMP_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
        "MPLBACKEND": "Agg",
    }
    report = target / "junit.xml"
    coverage = target / "coverage.json"
    with tempfile.TemporaryDirectory(dir=target) as scratch, (target / "test.log").open("w") as log:
        code = subprocess.run(
            [
                python,
                "-m",
                "pytest",
                "--tb=short",
                "--basetemp",
                scratch,
                "-W",
                "error",
                "--junitxml",
                report,
                "--cov=gokit",
                "--cov-report=term-missing",
                f"--cov-report=json:{coverage}",
            ],
            env=env,
            cwd=ROOT,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    if code.returncode != 0:
        raise RuntimeError(f"Tests failed. See {target / 'test.log'}")
    cases = list(ET.parse(report).iter("testcase"))
    skipped = sum(c.find("skipped") is not None for c in cases)
    data = json.loads(coverage.read_text())
    modules = {}
    for name, d in data["files"].items():
        mod = name.replace("\\", "/").split("gokit/")[-1].removesuffix(".py")
        modules[mod] = d["summary"]["percent_covered"]
    total = data["totals"]["percent_covered"]
    values = [modules[k] for k in CRITICAL]
    if not cases or len(cases) == skipped or min(values) < 90:
        raise ValueError(f"Review coverage in {coverage}")
    record = [
        *versions,
        len(cases) - skipped,
        skipped,
        round(total, 2),
        *[round(v, 2) for v in values],
    ]
    print(record, flush=True)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("interpreters", nargs="*", default=[sys.executable])
    parser.add_argument("--out", type=Path, default=OUT / "matrix.tsv")
    args = parser.parse_args()
    records = [test(p) for p in args.interpreters]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="") as handle:
        csv.writer(handle, delimiter="\t", lineterminator="\n").writerows([HEADER, *records])


if __name__ == "__main__":
    main()
