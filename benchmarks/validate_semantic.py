"""Independent term scores on a branching graph, followed by NumPy aggregation."""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from importlib.metadata import version
from itertools import combinations_with_replacement
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from benchlib import read_table, save_json, sha256, single_thread, table
from goatools.obo_parser import GODag
from goatools.semantic import TermCounts, lin_sim, resnik_sim
from goatools.semsim.termwise.wang import SsWang
from scipy.spatial.distance import jaccard

from gokit.cache.obo_cache import load_or_build_obo_cache
from gokit.core.enrichment import OraRunner
from gokit.core.propagation import propagate_gene_to_go
from gokit.core.semantic import StudyTermSet, pairwise_semantic_similarity


def fixture(path: Path):
    root = "GO:0008150"
    ids = [root] + [f"GO:{i:07d}" for i in range(1, 7)]
    # Terms 5 and 6 share two parents. The highest IC is not tied to a fixed depth.
    dag = [[], [0], [0], [1], [1], [2, 3], [2, 3]]
    with path.open("w") as f:
        f.write("format-version: 1.2\n\n")
        for i, parents in enumerate(dag):
            f.write(f"[Term]\nid: {ids[i]}\nname: synthetic {i}\nnamespace: biological_process\n")
            for parent in parents:
                f.write(f"is_a: {ids[parent]} ! synthetic {parent}\n")
            if i == 4:
                f.write(f"relationship: part_of {ids[2]} ! other branch\n")
            f.write("\n")
    assignment = [2, 2, 2, 2, 2, 2, 3, 4, 4, 5, 5, 6]
    return ids, {str(i): {ids[j]} for i, j in enumerate(assignment)}


def compare(path: Path):
    ids, assoc = fixture(path)
    dag = GODag(str(path), optional_attrs={"relationship"}, prt=None)
    tc = TermCounts(dag, assoc)
    if tc.get_total_count("biological_process") != len(assoc):
        raise ValueError("GOATOOLS information denominator differs from fixture size")
    wang = SsWang(ids, dag)
    wang_part = SsWang(ids, dag, relationships={"part_of"})
    ref = {
        "resnik": lambda a, b: resnik_sim(a, b, dag, tc),
        "lin": lambda a, b: lin_sim(a, b, dag, tc),
        "wang": wang.get_sim,
        "wang_part_of": wang_part.get_sim,
    }
    sets = [StudyTermSet(str(i), {go}) for i, go in enumerate(ids)]
    sets += [StudyTermSet("mixed_a", set(ids[2:5])), StudyTermSet("mixed_b", set(ids[4:]))]

    def expand(study):
        items = set().union(*(dag[t].get_all_parents() | {t} for t in study.go_ids))
        return np.array([t in items for t in ids])

    for kind in ["jaccard", *ref]:
        policy = ["is_a", "part_of"] if kind == "wang_part_of" else ["is_a"]
        graph = load_or_build_obo_cache(path, path.parent, relationships=policy)
        engine = OraRunner(
            population_genes=set(assoc),
            go_to_namespace=graph.go_to_namespace,
            gene_to_go=propagate_gene_to_go(assoc, graph.go_to_ancestors),
        )
        if kind in ("lin", "resnik"):
            if any(tc.get_count(t) != engine.go_to_pop_count[t] for t in ids):
                raise ValueError("Propagated counts differ between gokit and GOATOOLS")
        matrix, _ = pairwise_semantic_similarity(
            sets,
            graph.go_to_ancestors,
            metric=kind.split("_")[0],
            go_to_pop_count=engine.go_to_pop_count,
            pop_n=len(assoc),
            go_to_parents=graph.go_to_parents,
            part_of=graph.part_of,
        )
        for a, b in combinations_with_replacement(sets, 2):
            if kind == "jaccard":
                expected = 1 - jaccard(expand(a), expand(b))
            else:
                array = np.array(
                    [[ref[kind](x, y) for y in sorted(b.go_ids)] for x in sorted(a.go_ids)]
                )
                expected = np.mean(np.r_[array.max(axis=0), array.max(axis=1)])
            value = matrix[a.study_id, b.study_id]
            yield (
                kind,
                a.study_id,
                b.study_id,
                value,
                float(expected),
                float(abs(value - expected)),
            )


def run(output: Path):
    output.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory() as tmp:
        rows = list(compare(Path(tmp) / "graph.obo"))
    with (output / "semantic.tsv").open("w", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(["method", "study_a", "study_b", "gokit", "reference", "absolute_error"])
        writer.writerows(rows)
    summary = {
        "goatools": version("goatools"),
        "scipy": version("scipy"),
        "n": len(rows),
        "maximum_absolute_error": max(r[-1] for r in rows),
    }
    (output / "semantic.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(summary)
    if not all(r[-1] <= 2e-12 for r in rows):
        raise RuntimeError("Unresolved semantic discrepancies")


def seed_check(output: Path):
    """Use reproducible hash order while recording reference-engine rounding variation."""
    output.mkdir(exist_ok=True, parents=True)
    report = {}
    with TemporaryDirectory() as tmp:
        prior = None
        with table(
            output / "semantic_seeds.tsv",
            ["seed", "method", "study_a", "study_b", "gokit", "reference", "absolute_error"],
        ) as f:
            for seed in (437, 0, 99):
                location = output if prior is None else Path(tmp)
                subprocess.run(
                    [sys.executable, Path(__file__).resolve(), "--out", location, "--single-seed"],
                    env=single_thread(seed),
                    check=True,
                )
                source = location / "semantic.tsv"
                records = list(read_table(source))
                scores = {}
                for row in records:
                    key = (row["method"], row["study_a"], row["study_b"])
                    scores[key] = (row["gokit"], float(row["reference"]))
                    f.writerow([seed, *key, row["gokit"], row["reference"], row["absolute_error"]])
                if len(scores) != len(records) or len(scores) != 225:
                    raise RuntimeError("Incomplete semantic run")
                if prior is None:
                    prior = scores
                if prior.keys() != scores.keys() or any(
                    prior[k][0] != v[0] for k, v in scores.items()
                ):
                    raise RuntimeError("Hash order changed a gokit score")
                deltas = [abs(v[1] - prior[k][1]) for k, v in scores.items()]
                report[str(seed)] = {
                    "identical_gokit_scores": len(scores),
                    "reference_changes": sum(d > 0 for d in deltas),
                    "max_change_in_reference": max(deltas),
                    "sha256": sha256(source),
                }
    save_json(output / "semantic_seeds.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("benchmarks/results"))
    parser.add_argument("--single-seed", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.single_seed:
        run(args.out)
    else:
        seed_check(args.out)
