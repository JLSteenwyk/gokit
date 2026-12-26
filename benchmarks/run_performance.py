"""Run isolated, randomized timing blocks, verifying the full results of each block."""

from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import random
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from statistics import median, quantiles

from benchlib import (
    BASE,
    GO,
    PUBLIC,
    RESULTS,
    ROOT,
    WORK,
    read_table,
    save_json,
    sha256,
    single_thread,
)
from prepare_public import lines

from gokit.core.inputs import InputSettings, prepare_inputs

UPSTREAM = "05ab697d18b13b410a650d895ecebbf68af8f9a3"
# N, term nodes, terms per gene, edge depth, parents, study size, study count, seed
SYNTH = {
    "small": (1000, 300, 3, 2, 1, 60, 1, 488),
    "medium": (5000, 2000, 5, 4, 1, 250, 1, 491),
    "batch": (5000, 2000, 5, 4, 1, 250, 8, 491),
    "branched": (16000, 5000, 7, 6, 2, 400, 4, 494),
}
MODES = {
    **{name: ["cold", "warm"] for name in SYNTH},
    **{name: ["cold", "warm", "counts", "items", "goatools"] for name in ("fly", "plant")},
    "historical": ["upstream", "legacy"],
}
FIELDS = [
    "case",
    "mode",
    "replicate",
    "order",
    "hash_seed",
    "n_studies",
    "rows",
    "elapsed_s",
    "cpu_s",
    "peak_mib",
    "setup_s",
    "inference_s",
    "first_s",
    "subsequent_s",
    "load_1m",
    "sha256",
]


def write_inputs(root, genes, mapping, studies, mapped_file):
    lines(root / "population.txt", genes)
    lines(root / mapped_file, (f"{g}\t{';'.join(sorted(mapping[g]))}" for g in genes))
    lines(root / "studies.tsv", (f"set{i}\tset{i}.txt" for i in range(len(studies))))
    for i, s in enumerate(studies):
        lines(root / f"set{i}.txt", sorted(s))


def synthetic(root, case):
    n, nt, d, h, b, s, k, seed = SYNTH[case]
    rand = random.Random(seed)
    genes = [f"G{x:05d}" for x in range(n)]
    terms = [f"GO:{x:07d}" for x in range(1, nt + 1)]
    obo = root / "graph.obo"
    layers = [[terms[0]], *[terms[j::h] for j in range(1, h + 1)]]
    with obo.open("w") as f:
        print("format-version: 1.2\ndata-version: synthetic\n", file=f)
        for lev, nodes in enumerate(layers):
            for t in nodes:
                print(f"[Term]\nid: {t}\nname: node {t}\nnamespace: biological_process", file=f)
                if lev:
                    prev = layers[lev - 1]
                    for parent in rand.sample(prev, min(b, len(prev))):
                        print(f"is_a: {parent}", file=f)
                print(file=f)
    mapping = {g: rand.sample(terms, d) for g in genes}
    studies = [rand.sample(genes, s) for _ in range(k)]
    write_inputs(root, genes, mapping, studies, "direct.tsv")
    return {
        "population": n,
        "terms": nt,
        "direct_per_gene": d,
        "depth": h,
        "parents": b,
        "study_size": s,
        "n_studies": k,
        "seed": seed,
        "obo": str(obo),
    }


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode().strip()


def historical(root):
    if git("rev-parse", UPSTREAM + "^{commit}") != UPSTREAM:
        raise RuntimeError("A full local history for the pinned upstream commit is required")
    for file in ("__init__.py", "core/__init__.py", "core/enrichment.py", "core/stats.py"):
        target = root / "upstream" / "gokit" / file
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(
            subprocess.check_output(["git", "show", f"{UPSTREAM}:src/gokit/{file}"], cwd=ROOT)
        )
    rand = random.Random(427)
    genes = [str(x) for x in range(3000)]
    terms = [f"GO:{i:07d}" for i in range(1000)]
    mapping = {g: rand.sample(terms, 8) for g in genes}
    studies = [rand.sample(genes, 240) for _ in range(3)]
    write_inputs(root, genes, mapping, studies, "expanded.tsv")
    return {
        "population": 3000,
        "terms": 1000,
        "direct_per_gene": 8,
        "study_size": 240,
        "n_studies": 3,
        "seed": 427,
        "obo": None,
    }


def public(root, name):
    for path in (PUBLIC / name).iterdir():
        if path.suffix in {".txt", ".tsv"}:
            shutil.copyfile(path, root / path.name)
    members = [line.split("\t") for line in (root / "studies.tsv").read_text().splitlines()]
    files = {
        "population": root / "population.txt",
        "association": root / "direct.tsv",
        "obo": GO,
        **{f"study:{k}": root / v for k, v in members},
    }
    run = prepare_inputs(files, InputSettings(id_type="str"), root / "prepare")
    mapping = run.runner.gene_to_go
    lines(root / "expanded.tsv", (f"{g}\t{';'.join(sorted(mapping[g]))}" for g in sorted(mapping)))
    return {
        "population": len(run.runner.population_genes),
        "terms": len(run.graph.go_to_namespace),
        "memberships": sum(map(len, mapping.values())),
        "n_studies": len(members),
        "study_size": [len(v) for v in run.studies.values()],
        "obo": str(GO),
    }


def execute(root, mode, seed):
    cache = root / ("persisted" if mode == "warm" else f"new{seed}")
    if mode == "cold" and cache.exists():
        raise ValueError("Cold cache is already populated")

    def index():
        return {p.name: p.stat().st_mtime_ns for p in cache.glob("obo/*.gocache")}

    before = index()
    cmd = [sys.executable, BASE / "perf_worker.py", root, mode, cache]
    load = os.getloadavg()[0]
    subprocess.run(cmd, env=single_thread(seed), check=True)
    if mode in {"cold", "warm"}:
        if len(index()) != 1 or (mode == "warm" and before and before != index()):
            raise ValueError("Unexpected ontology cache write")
        output = root / "output" / "all_studies.tsv"
    else:
        output = root / "verification.tsv"
    return {
        **json.loads((root / "time.json").read_text()),
        "load_1m": load,
        "sha256": sha256(output),
    }, output


def verify(first, second):
    """Independently recheck all counts and both probabilities regardless of sort order."""

    def load(path):
        out = {}
        for row in read_table(path):
            key = row["study_id"], row["GO"]
            if key in out:
                raise ValueError(f"Duplicate result {key}")
            out[key] = (
                tuple(int(row[k]) for k in ("study_count", "study_n", "pop_count", "pop_n")),
                float(row["p_uncorrected"]),
                float(row["p_adjusted"]),
            )
        return out

    a, b = load(first), load(second)
    if not a or a.keys() != b.keys():
        raise ValueError("Different nonempty families required for review")
    error = 0
    for key, (counts, p, q) in a.items():
        other, u, v = b[key]
        if counts != other:
            raise ValueError(f"Different counts for {key}")
        for x, y in ((p, u), (q, v)):
            tol = 2e-12 if y >= 1e-4 else 1e-8 * y
            if not (0 <= x <= 1 and 0 <= y <= 1) or abs(x - y) > tol or (x <= 0.05) != (y <= 0.05):
                raise ValueError(f"Different tests for {key}: {x} {y}")
            error = max(error, abs(x - y))
    return len(a), error


def describe(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r["case"] + "/" + r["mode"]].append(r)
    out = {}
    for k, values in groups.items():
        stats = {"n": len(values), "rows": int(values[0]["rows"])}
        for col in (
            "elapsed_s",
            "cpu_s",
            "peak_mib",
            "setup_s",
            "inference_s",
            "first_s",
            "subsequent_s",
            "load_1m",
            "studies_per_s",
        ):
            if col == "studies_per_s":
                data = [float(r["n_studies"]) / float(r["elapsed_s"]) for r in values]
            else:
                data = [float(r[col]) for r in values if r.get(col, "") != ""]
            if data:
                q = quantiles(data, n=4, method="inclusive") if len(data) > 1 else data * 3
                stats[col] = {"median": median(data), "q1": q[0], "q3": q[-1]}
        out[k] = stats
    return out


def installed(name):
    try:
        return version(name)
    except PackageNotFoundError:
        return None


def machine():
    cpu = platform.processor()
    if Path("/proc/cpuinfo").exists():
        cpu = next(
            (
                s.split(":")[-1].strip()
                for s in Path("/proc/cpuinfo").read_text().splitlines()
                if s.startswith("model name")
            ),
            cpu,
        )
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "processor": cpu,
        "logical_cpus": os.cpu_count(),
        "revision": git("rev-parse", "HEAD"),
        "upstream": UPSTREAM,
        "started": datetime.now(timezone.utc).isoformat(),
        "versions": {
            name: installed(name) for name in ["gokit", "goatools", "numpy", "scipy", "statsmodels"]
        },
        "one_thread": [
            "OPENBLAS_NUM_THREADS",
            "MKL_NUM_THREADS",
            "OMP_NUM_THREADS",
            "NUMEXPR_NUM_THREADS",
        ],
    }


def main(output, reps=7, smoke=False):
    if reps < 1:
        raise ValueError("At least one measured replicate is required")
    output.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    cases = ["small", "medium"] if smoke else list(MODES)
    env = machine()
    env.update({"reps": reps, "cases": {}, "comparisons": {}, "order_seed": 6541})
    order = random.Random(env["order_seed"])
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        roots = {case: Path(tmp) / case for case in cases}
        baseline = {}
        for case, root in roots.items():
            root.mkdir()
            spec = (
                synthetic(root, case)
                if case in SYNTH
                else historical(root)
                if case == "historical"
                else public(root, case)
            )
            save_json(root / "case.json", spec)
            summary = {k: v for k, v in spec.items() if k != "obo"}
            summary["input_sha256"] = {
                p.name: sha256(p) for p in sorted(root.iterdir()) if p.suffix in (".tsv", ".txt")
            }
            if spec["obo"]:
                summary["obo_sha256"] = sha256(Path(spec["obo"]))
            env["cases"][case] = summary
            if case != "historical":
                data, path = execute(root, "warm", 601)
                if case in ("plant", "fly"):
                    ref = json.loads((RESULTS / "public.json").read_text())["isa"][case]
                    if data["sha256"] != ref["table_sha256"]:
                        raise ValueError("Primary results differ from verified public comparison")
                baseline[case] = data["sha256"]
                shutil.copyfile(path, root / "expected.tsv")
        raw = output / "performance.tsv"
        hashes = {}
        with raw.open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS, delimiter="\t", lineterminator="\n")
            writer.writeheader()
            for rep in range(reps):
                seed = 709 + rep
                jobs = [(case, mode) for case in cases for mode in MODES[case]]
                order.shuffle(jobs)
                for i, (case, mode) in enumerate(jobs):
                    root = roots[case]
                    data, path = execute(root, mode, seed)
                    sha = data["sha256"]
                    key = case + "/" + mode
                    if mode in {"warm", "cold"} and sha != baseline[case]:
                        raise ValueError("CLI result changed between cache states")
                    if hashes.setdefault(key, sha) != sha:
                        raise ValueError("Unstable output " + key)
                    if rep == 0:
                        expected = root / "expected.tsv"
                        if not expected.exists():
                            shutil.copyfile(path, expected)
                        n, err = verify(expected, path)
                        env["comparisons"][key] = {"rows": n, "max_abs_error": err, "sha256": sha}
                    n = env["comparisons"][key]["rows"]
                    writer.writerow(
                        {
                            "case": case,
                            "mode": mode,
                            "replicate": rep,
                            "order": i,
                            "hash_seed": seed,
                            "n_studies": env["cases"][case]["n_studies"],
                            "rows": n,
                            **data,
                        }
                    )
                    handle.flush()
                    print(
                        rep,
                        key,
                        n,
                        round(data["elapsed_s"], 4),
                        round(data["peak_mib"], 1),
                        flush=True,
                    )
    env["finished"] = datetime.now(timezone.utc).isoformat()
    env["summary"] = describe(list(read_table(raw)))
    save_json(output / "performance.json", env)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=WORK / "timings")
    parser.add_argument("--reps", type=int, default=7)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    main(args.out, args.reps, args.smoke)
