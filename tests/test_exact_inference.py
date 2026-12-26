"""Check the complete conditional experiment independently of the implementation."""

from fractions import Fraction
from math import comb

import pytest

from gokit.core import stats
from gokit.core.enrichment import run_ora


def test_every_feasible_table_through_12():
    for nn in range(1, 13):
        for n in range(nn + 1):
            for count in range(nn + 1):
                weights = {
                    k: comb(count, k) * comb(nn - count, n - k)
                    for k in range(max(0, count + n - nn), min(count, n) + 1)
                }
                for k, w in weights.items():
                    args = dict(pop_n=nn, study_n=n, pop_count=count, study_count=k)
                    den = comb(nn, n)
                    assert (
                        stats.fisher_two_sided(**args)
                        == sum(x for x in weights.values() if x <= w) / den
                    )
                    assert (
                        stats.fisher_right_tail(**args)
                        == sum(x for i, x in weights.items() if i >= k) / den
                    )
                    assert (
                        stats.fisher_left_tail(**args)
                        == sum(x for i, x in weights.items() if i <= k) / den
                    )


def model(mode="both", method="fdr_bh", ns="all"):
    return run_ora(
        population_genes=set("abcdefghijkl"),
        study_genes=set("abcd"),
        gene_to_go={g: {"first" if g <= "f" else "second"} for g in "abcdefghij"},
        go_to_namespace={"first": "biological_process", "second": "molecular_function"},
        namespace_filter=ns,
        test_direction=mode,
        method=method,
    )


def test_default_and_legacy_probabilities():
    row = next(r for r in model() if r.go_id == "first")
    assert row.p_uncorrected == float(Fraction(2, 33))
    assert model("two-sided") == model()
    legacy = next(r for r in model("legacy") if r.go_id == "first")
    assert legacy.p_uncorrected == float(Fraction(1, 33))
    assert row.direction == "over"
    assert row.pop_n == 12  # two unannotated genes are in the supplied sampling frame


def test_eligible_family_constant_before_observing_study():
    rows = model("over", "bonferroni")
    assert len(rows) == 2
    assert rows[0].p_adjusted == float(Fraction(2, 33))
    assert rows[1].study_count == 0 and rows[1].p_uncorrected == 1
    assert rows[1].direction == "under"
    assert model("under")[0].direction == "under"
    assert len(model("legacy-over")) == 1
    assert model("over", "bonferroni", "BP")[0].p_adjusted == float(Fraction(1, 33))


def test_tie_no_effect_and_invalid_inputs():
    [row] = run_ora(
        population_genes={"a", "b"},
        study_genes={"a"},
        gene_to_go={"a": {"term"}, "b": {"term"}},
        go_to_namespace={},
        namespace_filter="all",
    )
    assert row.direction == "equal"
    assert row.p_uncorrected == 1
    with pytest.raises(ValueError):
        model("unsupported")
    with pytest.raises(ValueError):
        stats.fisher_two_sided(pop_n=10, pop_count=8, study_n=4, study_count=0)
    with pytest.raises(ValueError):
        run_ora(
            population_genes={"a"},
            study_genes={"b"},
            gene_to_go={},
            go_to_namespace={},
            namespace_filter="all",
        )


def test_extremes_and_asymmetric_table():
    p = stats.fisher_two_sided(pop_n=10_000, pop_count=100, study_n=100, study_count=100)
    assert p == 1 / comb(10_000, 100) and p > 0
    args = dict(pop_n=10, pop_count=3, study_n=4, study_count=3)
    assert stats.fisher_two_sided(**args) == stats.fisher_right_tail(**args)
    assert stats.fisher_two_sided(pop_n=20, pop_count=10, study_n=10, study_count=0) == 2 / comb(
        20, 10
    )
