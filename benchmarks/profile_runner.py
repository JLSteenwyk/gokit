"""Measure the population preparation and repeated-study calculation in isolation."""

from __future__ import annotations

import cProfile
import io
import pstats
import random
from pathlib import Path

from gokit.core.enrichment import OraRunner


def exercise() -> int:
    rng = random.Random(427)
    population = [str(i) for i in range(3_000)]
    terms = [f"GO:{i:07d}" for i in range(1_000)]
    assoc = {g: set(rng.sample(terms, 8)) for g in population}
    groups = [set(rng.sample(population, 240)) for _ in range(3)]
    runner = OraRunner(
        population_genes=set(population),
        gene_to_go=assoc,
        go_to_namespace=dict.fromkeys(terms, "biological_process"),
    )
    return sum(len(runner.run_study(study_genes=g, namespace_filter="all")) for g in groups)


if __name__ == "__main__":
    profile = cProfile.Profile()
    rows = profile.runcall(exercise)
    buf = io.StringIO()
    pstats.Stats(profile, stream=buf).strip_dirs().sort_stats("tottime").print_stats(15)
    print(f"{rows} rows returned by {Path(__file__).name}")
    print(buf.getvalue())
