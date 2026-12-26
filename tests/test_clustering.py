"""Average linkage contracts, including empty studies and ties."""

import csv
import json
import random
from itertools import combinations, permutations, product
from pathlib import Path
from statistics import fmean

import pytest

from gokit.cli.main import main
from gokit.core.clustering import Merge, average_linkage
from gokit.core.manifest import sha256_file
from gokit.core.semantic import StudyTermSet
from gokit.report.comparison import write_clusters

MINI = Path(__file__).resolve().parents[1] / "examples" / "mini"


def matrix(ids, score):
    return {(a, b): 1.0 if a == b else score for a, b in product(ids, repeat=2)}


def test_ties_use_smallest_labels_and_ignore_input_order():
    scores = matrix("abcd", 0.25)
    expected = [Merge(0, 1, 0.75, 2), Merge(4, 2, 0.75, 3), Merge(5, 3, 0.75, 4)]
    for order in permutations("abcd"):
        names, actual = average_linkage(order, scores)
        assert names == list("abcd")
        assert actual == expected


def test_all_pair_means_against_explicit_study_sets():
    # Recompute every potential merge from the original scores, without a recurrence.
    rng = random.Random(156)
    for n in range(2, 19):
        names = [str(i) for i in range(n)]
        scores = matrix(names, 0.0)
        for a, b in combinations(names, 2):
            scores[a, b] = scores[b, a] = rng.random()
        labels, merges = average_linkage(names, scores)
        live = {i: {name} for i, name in enumerate(labels)}
        assert len(merges) == n - 1
        for idx, merge in enumerate(merges, n):
            options = {
                frozenset((i, j)): fmean(1 - scores[a, b] for a, b in product(live[i], live[j]))
                for i, j in combinations(live, 2)
            }
            assert frozenset((merge.left, merge.right)) == min(options, key=options.__getitem__)
            assert merge.distance == pytest.approx(min(options.values()), abs=1e-15)
            live[idx] = live.pop(merge.left) | live.pop(merge.right)
            assert merge.size == len(live[idx])
        assert len(live) == 1 and merges[-1].size == n


def test_reject_unusable_matrix():
    with pytest.raises(ValueError, match="unique"):
        average_linkage(["dup", "dup"], {})
    with pytest.raises(ValueError, match="unit self"):
        average_linkage(["a"], {})
    scores = matrix("ab", 0.5)
    for wrong in (float("nan"), -0.1, 2.0, 0.6):
        scores["b", "a"] = wrong
        with pytest.raises(ValueError, match="symmetric"):
            average_linkage(["a", "b"], scores)
    del scores["a", "b"]
    with pytest.raises(ValueError, match="symmetric"):
        average_linkage(["a", "b"], scores)


def read(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def test_empty_studies_are_reported_separately(tmp_path):
    a = StudyTermSet("a", {"t"})
    b = StudyTermSet("b", set())
    c = StudyTermSet("c", {"y"})
    path = tmp_path / "tree.tsv"
    for nonempty in ([], [a], [a, c]):
        write_clusters(path, [b, *nonempty], matrix("ac", 0.2))
        rows = read(path)
        assert rows[-1]["type"] == "excluded_empty" and rows[-1]["study_id"] == "b"
        assert sum(r["type"] == "merge" for r in rows) == max(0, len(nonempty) - 1)
        assert sum(r["type"] == "leaf" for r in rows) == len(nonempty)


def cli(tmp):
    return [
        "enrich",
        "--studies",
        str(MINI / "studies.tsv"),
        "--assoc",
        str(MINI / "positive.tsv"),
        "--population",
        str(MINI / "population.txt"),
        "--obo",
        str(MINI / "toy.obo"),
        "--cache-dir",
        str(tmp / "cache"),
        "--out",
        str(tmp / "batch"),
        "--relationships",
        "is_a,part_of",
        "--cluster-studies",
    ]


@pytest.mark.parametrize("metric", ["jaccard", "lin", "wang"])
def test_cli_roundtrip_and_manifest(tmp_path, metric):
    args = cli(tmp_path) + [
        "--compare-semantic",
        "--semantic-min-padjsig",
        ".05",
        "--semantic-metric",
        metric,
    ]
    assert main(args) == 0
    folder = tmp_path / "batch"
    tree = folder / "study_clusters.tsv"
    rows = read(tree)
    assert [r["type"] for r in rows] == ["leaf"] * 3 + ["merge"] * 2
    sim = read(folder / "semantic_similarity.tsv")
    names = [r["study_id"] for r in sim]
    scores = {(r["study_id"], s): float(r[s]) for r in sim for s in names}
    labels, merges = average_linkage(names, scores)
    assert labels == [r["study_id"] for r in rows[:3]]
    for i, (m, r) in enumerate(zip(merges, rows[3:], strict=True), 3):
        assert (m.left, m.right, m.distance, m.size) == (
            int(r["left"]),
            int(r["right"]),
            float(r["dissimilarity"]),
            int(r["size"]),
        )
        assert int(r["node"]) == i
    if metric == "jaccard":
        assert merges == [Merge(0, 2, 0.0, 2), Merge(3, 1, 0.8, 3)]
    manifest = json.loads((tmp_path / "batch.manifest.json").read_text())
    assert manifest["settings"]["semantic"]["clustering"] == "average_linkage"
    assert {f["label"]: f["sha256"] for f in manifest["outputs"]}["clusters"] == sha256_file(tree)


def test_cli_filters_and_guards(tmp_path, capsys):
    args = cli(tmp_path)
    assert main(args) == 1
    assert "requires --compare-semantic" in capsys.readouterr().err
    args += ["--compare-semantic"]
    assert main([*args, "--semantic-metric", "resnik"]) == 1
    assert "bounded" in capsys.readouterr().err
    assert main([*args, "--semantic-min-padjsig", "0"]) == 0
    assert "no clustering merges" in capsys.readouterr().err
    assert [r["type"] for r in read(tmp_path / "batch/study_clusters.tsv")] == [
        "excluded_empty"
    ] * 3
