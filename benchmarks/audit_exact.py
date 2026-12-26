"""Re-derive every public probability with integer enumeration and rational BH.

This reference has no dependency on gokit, SciPy, GOATOOLS or statsmodels.
"""

from collections import Counter, defaultdict
from fractions import Fraction
from functools import cache
from math import comb

from benchlib import RESULTS, read_table, save_json


@cache
def enumerated(total, draws, successes):
    """Sum probability-ordered masses, including all outcomes tied with the observation."""
    lo, hi = max(0, draws + successes - total), min(draws, successes)
    weights = [comb(successes, k) * comb(total - successes, draws - k) for k in range(lo, hi + 1)]
    denominator = comb(total, draws)
    if sum(weights) != denominator:
        raise ValueError("Inconsistent conditional distribution")
    partial, numerators = 0, {}
    for mass, frequency in sorted(Counter(weights).items()):
        partial += mass * frequency
        numerators[mass] = partial
    return lo, tuple(numerators[w] for w in weights), denominator


def verify(rows):
    margins = {(int(r["pop_n"]), int(r["study_n"])) for r in rows}
    if len(margins) != 1 or len({r["GO"] for r in rows}) != len(rows):
        raise ValueError("Invalid family")
    total, draws = margins.pop()
    estimates = []
    for row in rows:
        lo, values, denom = enumerated(total, draws, int(row["pop_count"]))
        index = int(row["study_count"]) - lo
        if not 0 <= index < len(values):
            raise ValueError("Observed count is outside the support")
        numerator = values[index]
        if float(Fraction(numerator, denom)) != float(row["p"]):
            raise ValueError(f"Different raw probability for {row['GO']}")
        estimates.append((numerator, row["GO"], float(row["bh"])))
    size = len(rows)
    best = Fraction(1)
    count = 0
    max_abs, max_rel = 0.0, 0.0
    for index, (number, term, observed) in reversed(list(enumerate(sorted(estimates), 1))):
        best = min(best, Fraction(number * size, denom * index))
        exact = best <= Fraction(1, 20)
        count += exact
        rounded = float(best)
        error = abs(rounded - observed)
        relative = error / rounded
        max_abs, max_rel = max(error, max_abs), max(relative, max_rel)
        discrepant = error > 2e-12 if rounded >= 1e-4 else relative > 1e-8
        if exact != (observed <= 0.05) or discrepant:
            raise ValueError(f"Rational BH mismatch at {term}")
    return dict(rows=size, selected=count, max_abs_bh=max_abs, max_rel_bh=max_rel)


def main():
    families = defaultdict(list)
    margins = set()
    for name in ("public", "coverage"):
        for row in read_table(RESULTS / (name + ".tsv.gz")):
            families["/".join(row[k] for k in ("policy", "species", "study"))].append(row)
            margins.add(tuple(int(row[k]) for k in ("pop_n", "study_n", "pop_count")))
    if len(families) != 12:
        raise ValueError("Missing family")
    checked = {key: verify(rows) for key, rows in families.items()}
    summary = dict(
        families=checked,
        distinct_margins=len(margins),
        support_points=sum(len(enumerated(*m)[1]) for m in margins),
        rounded_raw_matches=sum(d["rows"] for d in checked.values()),
        rational_decision_matches=sum(d["rows"] for d in checked.values()),
        max_abs_bh=max(d["max_abs_bh"] for d in checked.values()),
        max_rel_bh=max(d["max_rel_bh"] for d in checked.values()),
    )
    save_json(RESULTS / "exact.json", summary)
    print({k: v for k, v in summary.items() if k != "families"})


if __name__ == "__main__":
    main()
