"""Estimate null rejection frequencies and power with replicate-level uncertainty."""

from __future__ import annotations

import argparse
import math
from collections import defaultdict
from fractions import Fraction
from importlib.metadata import version
from statistics import fmean, stdev

import numpy as np
from benchlib import ALPHA, GO, PUBLIC, RESULTS, WORK, read_table, save_json, table

from gokit.core.enrichment import OraRunner
from gokit.core.inputs import InputSettings, prepare_inputs
from gokit.core.stats import adjust_pvalues, fisher_probability

SEED = 172935
HEADER = [
    "scenario",
    "mode",
    "replicate",
    "population",
    "study",
    "tested_null",
    "signals",
    "raw_fp",
    "bh_fp",
    "bh_tp",
    "min_p",
]
# (name, null probability, number of signals, study size, random stream)
DESIGNS = [
    ("sparse", 0.02, 0, 200, 1),
    ("null", 0.10, 0, 200, 2),
    ("dense", 0.35, 0, 200, 3),
    ("signal", 0.10, 5, 200, 4),
    ("small", 0.10, 5, 100, 5),
    ("large", 0.10, 5, 400, 6),
    ("random_loss", 0.10, 5, 200, 4),
    ("study_loss", 0.10, 0, 200, 2),
    ("background", 0.10, 0, 200, 2),
]


def matrices(design, reps):
    """Use binomial counts, equivalent to independent membership indicators."""
    name, p, signals, n, seed = design
    rng = np.random.default_rng([SEED, seed])
    total = 2000
    probs = np.full(50, p)
    probs[:signals] = 0.22
    hits = rng.binomial(n, probs, size=(reps, 50))
    rest = rng.binomial(total - n, p, size=(reps, 50))
    if name in {"random_loss", "study_loss"}:
        hits = rng.binomial(hits, 0.5)
    if name == "random_loss":
        rest = rng.binomial(rest, 0.5)
    if name == "background":
        rest += rng.binomial(2000, 0.02, size=(reps, 50))
        total += 2000
    return total, hits, rest


def control(total, n, cols, mode, pvalues, adjusted):
    """Cross-check the count shortcut against an explicit gene table once per design."""
    genes = [str(i) for i in range(total)]
    mapping = defaultdict(set)
    for i, a, b in cols:
        for g in genes[:a] + genes[n : n + b]:
            mapping[g].add(str(i))
    runner = OraRunner(population_genes=set(genes), gene_to_go=mapping, go_to_namespace={})
    rows = runner.run_study(study_genes=set(genes[:n]), namespace_filter="all", test_direction=mode)
    actual = {int(r.go_id): (r.p_uncorrected, r.p_adjusted) for r in rows}
    expected = {i: (p, q) for (i, _, _), p, q in zip(cols, pvalues, adjusted, strict=True)}
    if actual != expected:
        raise ValueError("Count shortcut differs from full run")


def synthetic(writer, reps):
    for design in DESIGNS:
        name, _, signals, n, _ = design
        total, hits, rest = matrices(design, reps)
        for rep, (a, b) in enumerate(zip(hits.tolist(), rest.tolist(), strict=True)):
            cols = [(i, x, y) for i, (x, y) in enumerate(zip(a, b, strict=True)) if x + y]
            if sum(i < signals for i, _, _ in cols) != signals:
                raise ValueError("Planted column missing")
            for mode in ("both", "legacy"):
                pvalues = [
                    fisher_probability(
                        pop_n=total,
                        pop_count=x + y,
                        study_n=n,
                        study_count=x,
                        alternative="both"
                        if mode == "both"
                        else ("over" if x * total >= n * (x + y) else "under"),
                    )
                    for i, x, y in cols
                ]
                adj = adjust_pvalues(pvalues, "fdr_bh")
                if rep == 0:
                    control(total, n, cols, mode, pvalues, adj)
                writer.writerow(
                    [
                        name,
                        mode,
                        rep,
                        total,
                        n,
                        len(cols) - signals,
                        signals,
                        sum(p <= ALPHA for p in pvalues[signals:]),
                        sum(q <= ALPHA for q in adj[signals:]),
                        sum(q <= ALPHA for q in adj[:signals]),
                        min(pvalues),
                    ]
                )
        print("Synthetic", name, reps, flush=True)


def public_null(writer, reps):
    root = PUBLIC / "fly"
    files = {
        "population": root / "population.txt",
        "study": root / "higher.txt",
        "association": root / "direct.tsv",
        "obo": GO,
    }
    run = prepare_inputs(files, InputSettings(id_type="str"), WORK / "cache")
    genes = sorted(run.runner.population_genes)
    rng = np.random.default_rng([SEED, 7])
    for rep in range(reps):
        sample = {genes[i] for i in rng.choice(len(genes), size=250, replace=False)}
        rows = run.runner.run_study(study_genes=sample, namespace_filter="all")
        writer.writerow(
            [
                "fly_null",
                "both",
                rep,
                len(genes),
                len(sample),
                len(rows),
                0,
                sum(r.p_uncorrected <= ALPHA for r in rows),
                sum(r.p_adjusted <= ALPHA for r in rows),
                0,
                min(r.p_uncorrected for r in rows),
            ]
        )
        if (rep + 1) % 200 == 0:
            print("Fly null", rep + 1, flush=True)


def exact_example():
    cases = {}
    for mode in ("both", "legacy"):
        mass = Fraction()
        values = []
        for x in range(5):
            prob = Fraction(math.comb(6, x) * math.comb(6, 4 - x), math.comb(12, 4))
            p = fisher_probability(
                pop_n=12,
                pop_count=6,
                study_n=4,
                study_count=x,
                alternative="both" if mode == "both" else ("over" if x >= 2 else "under"),
            )
            if p <= ALPHA:
                mass += prob
            values.append({"hits": x, "p": p, "null_mass": str(prob)})
        cases[mode] = {"cases": values, "raw_fpr": str(mass)}
    return cases


def wilson(k, n):
    z = 1.959963984540054
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [max(0, centre - half), min(1, centre + half)]


def summary(path):
    series = defaultdict(lambda: defaultdict(list))
    for row in read_table(path):
        data = series[row["scenario"]][row["mode"]]
        nulls, signals, raw, fp, tp = (int(row[k]) for k in HEADER[5:10])
        data.append(
            (
                raw / nulls,
                fp / (fp + tp) if fp + tp else 0,
                int(fp + tp > 0),
                tp / signals if signals else None,
            )
        )
    report = {
        "seed": SEED,
        "alpha": ALPHA,
        "numpy": version("numpy"),
        "illustration": exact_example(),
        "designs": {},
    }
    for name, modes in series.items():
        bymode = report["designs"][name] = {}
        for mode, values in modes.items():
            n = len(values)
            measures = bymode[mode] = {"replicates": n}
            for label, col in zip(
                ["raw_fpr", "fdr", "any", "power"], zip(*values, strict=True), strict=True
            ):
                if col[0] is not None:
                    measures[label] = {"mean": fmean(col), "mcse": stdev(col) / math.sqrt(n)}
                    if label == "any":
                        measures[label].update(
                            {"events": sum(col), "wilson95": wilson(sum(col), n)}
                        )
    return report


def main(reps, fly_reps):
    path = RESULTS / "simulation.tsv.gz"
    with table(path, HEADER) as writer:
        synthetic(writer, reps)
        public_null(writer, fly_reps)
    report = summary(path)
    save_json(RESULTS / "simulation.json", report)
    for name, modes in report["designs"].items():
        print(name, {m: round(d["fdr"]["mean"], 4) for m, d in modes.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replicates", default=5000, type=int)
    parser.add_argument("--fly-replicates", default=1000, type=int)
    args = parser.parse_args()
    main(args.replicates, args.fly_replicates)
