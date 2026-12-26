from __future__ import annotations

from gokit.core.semantic import StudyTermSet, pairwise_semantic_similarity


def _fixture():
    studies = [
        StudyTermSet(study_id="a", go_ids={"GO:0000002"}),
        StudyTermSet(study_id="b", go_ids={"GO:0000003"}),
    ]
    go_to_anc = {
        "GO:0000002": {"GO:0000001"},
        "GO:0000003": {"GO:0000001"},
        "GO:0000001": set(),
    }
    go_to_parents = {
        "GO:0000002": {"GO:0000001"},
        "GO:0000003": {"GO:0000001"},
        "GO:0000001": set(),
    }
    go_to_pop = {
        "GO:0000001": 100,
        "GO:0000002": 30,
        "GO:0000003": 20,
    }
    pop_n = 100
    return studies, go_to_anc, go_to_parents, go_to_pop, pop_n


def test_resnik_and_lin_and_wang_compute() -> None:
    studies, go_to_anc, go_to_parents, go_to_pop, pop_n = _fixture()

    for metric in ["resnik", "lin", "wang"]:
        matrix, top_pairs = pairwise_semantic_similarity(
            studies,
            go_to_anc,
            metric=metric,
            go_to_pop_count=go_to_pop,
            pop_n=pop_n,
            go_to_parents=go_to_parents,
            top_k=3,
        )
        assert ("a", "b") in matrix
        assert 0.0 <= matrix[("a", "b")]
        assert ("a", "b") in top_pairs


def test_jaccard_path_works() -> None:
    studies, go_to_anc, _, _, _ = _fixture()
    matrix, _ = pairwise_semantic_similarity(studies, go_to_anc, metric="jaccard")
    assert 0.0 <= matrix[("a", "b")] <= 1.0


def test_singleton_scores_and_empty_policy():
    import math

    import pytest

    terms = [StudyTermSet(name, {name}) for name in ("a", "b", "root")] + [
        StudyTermSet("empty", set()),
        StudyTermSet("empty2", set()),
    ]
    ancestors = {
        "a": {"parent", "root"},
        "b": {"parent", "root"},
        "parent": {"root"},
        "root": set(),
    }
    parents = {"a": {"parent"}, "b": {"parent"}, "parent": {"root"}, "root": set()}
    expected = {
        "resnik": math.log(2),
        "lin": 2 * math.log(2) / (math.log(4) + math.log(10)),
        "wang": (0.8 + 0.64 + 0.6 + 0.48) / (2 + 0.8 + 0.64 + 0.6 + 0.48),
        "jaccard": 2 / 4,
    }
    for metric, value in expected.items():
        matrix, pairs = pairwise_semantic_similarity(
            terms,
            ancestors,
            metric=metric,
            go_to_pop_count={"a": 25, "b": 10, "parent": 50, "root": 100},
            pop_n=100,
            go_to_parents=parents,
            part_of={"b": {"parent"}},
        )
        assert matrix["a", "b"] == pytest.approx(value)
        assert matrix["a", "b"] == matrix["b", "a"]
        assert matrix["empty", "a"] == matrix["empty", "empty2"] == 0
        assert matrix["root", "root"] == (0 if metric == "resnik" else 1)
        assert matrix["a", "a"] == pytest.approx(math.log(4) if metric == "resnik" else 1)
        if metric != "jaccard":
            assert pairs["a", "b"][0][:2] == ("a", "b")


def test_both_best_match_directions_and_ties():
    import pytest

    studies = [StudyTermSet("a", {"x", "y", "z"}), StudyTermSet("b", {"x", "t"})]
    matrix, top = pairwise_semantic_similarity(studies, {}, metric="wang", go_to_parents={})
    assert matrix["a", "b"] == pytest.approx(2 / 5)
    assert top["a", "b"] == [("x", "x", 1), ("y", "t", 0), ("z", "t", 0)]
    assert top["b", "a"] == [("x", "x", 1), ("t", "x", 0)]


def test_reject_inconsistent_frequencies_and_invalid_settings():
    import pytest

    studies, anc, _, counts, total = _fixture()
    for kwargs in [
        {"metric": "wang"},
        {"metric": "resnik"},
        {"metric": "lin"},
        {"metric": "invalid"},
        {"top_k": -1},
    ]:
        with pytest.raises(ValueError):
            pairwise_semantic_similarity(studies, anc, **kwargs)
    with pytest.raises(ValueError, match="propagated"):
        pairwise_semantic_similarity(
            studies, anc, metric="lin", pop_n=total, go_to_pop_count={**counts, "GO:0000001": 2}
        )
    with pytest.raises(ValueError, match="unique"):
        pairwise_semantic_similarity(studies * 2, anc)
