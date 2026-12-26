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


@pytest.mark.parametrize("alternative", ["both", "over", "under"])
def test_numpy_integer_margins_do_not_overflow_or_wrap(alternative):
    import numpy as np

    # Intermediate hypergeometric weights exceed the range of a machine word.
    # Unsigned inputs can also wrap in the feasibility check for sparse tables.
    weights = [comb(40, k) * comb(70, 23 - k) for k in range(24)]
    observed = weights[14]
    numerator = {
        "over": sum(weights[14:]),
        "under": sum(weights[:15]),
        "both": sum(w for w in weights if w <= observed),
    }[alternative]
    for dtype in (np.int32, np.int64, np.uint64):
        stats._exact.cache_clear()
        p = stats.fisher_probability(
            pop_n=dtype(110),
            pop_count=dtype(40),
            study_n=dtype(23),
            study_count=dtype(14),
            alternative=alternative,
        )
        assert p == numerator / comb(110, 23)
        assert type(p) is float


def test_nonintegral_counts_are_rejected_before_trivial_tails():
    with pytest.raises(TypeError):
        stats.fisher_right_tail(pop_n=12, pop_count=6.5, study_n=4, study_count=0)


def test_low_precision_input_probabilities_are_adjusted_in_binary64():
    import numpy as np

    values = [np.float16(0.05 / 29)] + [np.float16(1)] * 28
    inputs = list(map(float, values))
    assert inputs[0] * 29 > 0.05
    for method in ("fdr_bh", "fdr_by", "holm", "bonferroni", "none"):
        adjusted = stats.adjust_pvalues(values, method)
        assert all(type(p) is float for p in adjusted)
        assert adjusted == stats.adjust_pvalues(inputs, method)
    assert stats.adjust_pvalues(values, "fdr_bh")[0] > 0.05
