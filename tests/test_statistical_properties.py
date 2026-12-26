"""Properties independent of any one reference library's tie tolerance."""

from math import comb

from hypothesis import given, settings
from hypothesis import strategies as st

from gokit.core.stats import adjust_pvalues, fisher_probability


@settings(max_examples=200, deadline=None, derandomize=True)
@given(st.tuples(*([st.integers(0, 100)] * 4)))
def test_probability_ordering_and_exact_complement(cells):
    a, b, c, d = cells
    total = sum(cells)
    n, m = a + b, a + c
    support = range(max(n + m - total, 0), min(n, m) + 1)
    den = comb(total, n)
    weights = {x: comb(m, x) * comb(total - m, n - x) for x in support}
    for alt, numerator in (
        ("both", sum(v for v in weights.values() if v <= weights[a])),
        ("over", sum(v for x, v in weights.items() if x >= a)),
        ("under", sum(v for x, v in weights.items() if x <= a)),
    ):
        assert (
            fisher_probability(pop_n=total, pop_count=m, study_n=n, study_count=a, alternative=alt)
            == numerator / den
        )


@settings(max_examples=90, deadline=None, derandomize=True)
@given(
    st.lists(
        st.floats(min_value=0, max_value=1, allow_infinity=False, allow_nan=False),
        min_size=1,
        max_size=100,
    )
)
def test_adjustments_do_not_depend_on_input_order(pvalues):
    for method in ("fdr_bh", "fdr_by", "bonferroni", "holm"):
        ordered = adjust_pvalues(sorted(pvalues), method)
        assert all(0 <= v <= 1 for v in ordered)
        assert ordered == sorted(ordered)
        assert ordered == sorted(adjust_pvalues(pvalues[::-1], method))
        assert all(v >= p or p - v <= 1e-15 for p, v in zip(sorted(pvalues), ordered, strict=True))


def test_long_support_uses_integer_complement_before_conversion():
    # Subtracting the floating-point mass of the central interval from one would give zero.
    n = 350
    assert fisher_probability(
        pop_n=2000, pop_count=1000, study_n=n, study_count=0, alternative="both"
    ) == 2 * comb(1000, n) / comb(2000, n)
    assert (
        fisher_probability(
            pop_n=4000, pop_count=2000, study_n=2000, study_count=0, alternative="both"
        )
        == 0.0
    )
