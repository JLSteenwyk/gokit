"""Generate fixed-margin tables, run SciPy, statsmodels and R, and retain all values."""

from __future__ import annotations

import argparse
import csv
import itertools
import json
import random
import subprocess
import tempfile
from importlib.metadata import version
from math import comb
from pathlib import Path

from scipy.stats import fisher_exact
from statsmodels.stats.multitest import multipletests

from gokit.core.stats import adjust_pvalues, fisher_probability

ALTERNATIVES = {"over": "greater", "under": "less", "both": "two.sided"}
METHODS = ("fdr_bh", "fdr_by", "holm", "bonferroni", "none")


def tables():
    for total in range(1, 13):
        for a in range(total + 1):
            for b in range(total - a + 1):
                for c in range(total - a - b + 1):
                    yield (a, b, c, total - a - b - c)
    yield from [
        (4, 0, 2, 6),
        (0, 5, 5, 0),
        (100, 0, 0, 9900),
        (0, 100, 9900, 0),
        (200, 300, 8400, 11100),
        (501, 499, 499, 501),
        (1, 999, 100, 98900),
    ]
    rng = random.Random(49317)
    for _ in range(500):
        # Bound the sampled margins so reference probabilities fit in binary64.
        yield (rng.randint(0, 40), rng.randint(0, 400), rng.randint(0, 500), rng.randint(0, 20000))


def vectors():
    rng = random.Random(392)
    return [
        [0.0],
        [1.0],
        [0, 1, 1e-280, 0.001, 0.001, 0.01, 0.04, 0.05, 0.1, 1],
        [0.5, 0.2, 0.05, 0.9, 0.75],
        [0.0005] * 25,
        *[[rng.random() ** 8 for _ in range(size)] for size in (2, 17, 100, 1000)],
    ]


def write(path, keys, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(keys)
        writer.writerows(rows)


def discrepancy(value, ref):
    absolute = abs(value - ref)
    relative = absolute / abs(ref) if ref else int(value != 0)
    failed = absolute > 2e-12 if ref >= 1e-4 else relative > 1e-8
    return absolute, relative, failed, (value <= 0.05) != (ref <= 0.05)


def summary(rows):
    return {
        "n": len(rows),
        "min_positive_p": min(r[-3] for r in rows if r[-3] > 0),
        **{
            name: {
                "max_abs_error": max(x[0] for x in diffs),
                "max_relative_error": max(x[1] for x in diffs),
                "outside_tolerance": sum(bool(x[2]) for x in diffs),
                "threshold_disagreements": sum(bool(x[3]) for x in diffs),
            }
            for name, idx in [("python_reference", -2), ("R", -1)]
            for diffs in [[discrepancy(r[-3], r[idx]) for r in rows]]
        },
    }


def run(output: Path):
    output.mkdir(exist_ok=True, parents=True)
    experiments = list(itertools.product(tables(), ALTERNATIVES))
    groups = vectors()
    with tempfile.TemporaryDirectory() as tmp:
        tab, p, answers = (Path(tmp) / x for x in ("table.tsv", "p.tsv", "r.txt"))
        write(
            tab,
            ["a", "b", "c", "d", "alternative"],
            [(*t, ALTERNATIVES[key]) for t, key in experiments],
        )
        write(p, ["group", "p"], [(i, v) for i, g in enumerate(groups) for v in g])
        subprocess.run(
            ["Rscript", "--vanilla", Path(__file__).with_name("reference.R"), tab, p, answers],
            check=True,
        )
        r_version, *lines = answers.read_text().splitlines()
    r = iter(map(float, lines))
    fisher = []
    for (a, b, c, d), key in experiments:
        val = fisher_probability(
            pop_n=a + b + c + d, pop_count=a + c, study_n=a + b, study_count=a, alternative=key
        )
        ref = fisher_exact([[a, b], [c, d]], alternative=ALTERNATIVES[key].replace(".", "-")).pvalue
        fisher.append((a, b, c, d, key, val, float(ref), next(r)))
    adjust = []
    for i, g in enumerate(groups):
        for method in METHODS:
            values = adjust_pvalues(g, method)
            ref = multipletests(g, method=method)[1] if method != "none" else g
            for raw, value, expected in zip(g, values, ref, strict=True):
                adjust.append((i, raw, method, value, float(expected), next(r)))
    if next(r, None) is not None:
        raise ValueError("Unexpected extra values in the R reference output")
    write(output / "fisher.tsv", ["a", "b", "c", "d", "alternative", "gokit", "scipy", "R"], fisher)
    write(output / "corrections.tsv", ["group", "p", "method", "gokit", "statsmodels", "R"], adjust)
    # The original comparison flagged two one-sided tables. Do not round
    # the decision or remove these cases. Prove the exact boundary separately.
    flagged = []
    for a, b, c, d, key, val, sci, rval in fisher:
        if any(discrepancy(val, v)[3] for v in (sci, rval)):
            boundary = (a, b, c, d, key) in {(3, 0, 0, 3, "over"), (0, 3, 3, 0, "under")}
            flagged.append(
                {
                    "cells": [a, b, c, d],
                    "alternative": key,
                    "gokit": val,
                    "scipy": sci,
                    "R": rval,
                    "verified_one_in_twenty": boundary and val == 1 / comb(6, 3),
                }
            )
    report = {
        "flagged_tables": flagged,
        "fisher": summary(fisher),
        "adjustment": summary(adjust),
        "R": r_version,
        "scipy": version("scipy"),
        "statsmodels": version("statsmodels"),
    }
    info = json.dumps(report, sort_keys=True, indent=2, allow_nan=False)
    (output / "numeric.json").write_text(info + "\n")
    print(info)
    if (
        any(not row["verified_one_in_twenty"] for row in flagged)
        or any(
            report["adjustment"][ref]["threshold_disagreements"]
            for ref in ("python_reference", "R")
        )
        or any(
            report[metric][ref]["outside_tolerance"]
            for metric in ("fisher", "adjustment")
            for ref in ("python_reference", "R")
        )
    ):
        raise RuntimeError("Review differences in the generated tables")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("benchmarks/results"))
    run(parser.parse_args().out)
