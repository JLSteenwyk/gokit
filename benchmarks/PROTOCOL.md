# Validation protocol

Set before inspecting the comparison results. Preserve mismatches in raw output and investigate disagreements before interpreting biological results.

## Conditional probabilities

Use the study-versus-remainder table in the order (study hits, study misses, remainder hits, remainder misses). Compare all feasible tables through total 12, selected symmetric and asymmetric extremes, and a seeded sample with larger margins. Include zero cells and degenerate margins. Test each of greater, less and probability-ordered two-sided alternatives in SciPy and R. Independently enumerate integer weights in the small-table tests.

Require absolute error at most 2 × 10^-12 for probabilities at least 10^-4 and relative error at most 10^-8 below this value. Check exact zero separately, never treating a small nonzero reference as zero. Values below binary64 range require an explicit underflow note. Flag all disagreements at 0.05 regardless of tolerance. Probability near-ties can be treated differently by R's tolerance. Diagnose rather than silently adjusting thresholds.

## Corrections and reference software

Compare unrounded probabilities after identical term selection. Verify BH, BY, Holm, Bonferroni and no adjustment against R and statsmodels (identity for none) on tied, boundary, tiny and seeded random vectors. Use the same numeric rule, require exact agreement in counts and record every classification disagreement. For GOATOOLS pre-expand the same memberships, then compare to native propagation separately. Use identical explicit population, study and correction families. Report tool versions, every unmatched term and any incompatible definitions.

## Performance and operating characteristics

Keep raw replicates. Measure isolated processes, set one numerical thread, report wall-clock time and peak resident memory. Separate cold ontology cache, persisted ontology cache and in-process reuse. Verify scientific outputs match before comparing timing. Compare like-for-like statistics across tools and flag setup differences. Do not infer speed from profiled code alone. Report uncertainty over independently sampled studies for null and planted conditions, and distinguish per-hypothesis false positives, per-study false discovery proportions and true-positive sensitivity. Use a fixed seed and test threshold 0.05.

### Observed boundary cases

The first strict run flagged two decisions for investigation. For the two complementary one-sided tables with margins (3,3) in a population of six at maximum separation, the exact numerator is one and the denominator is 20. In both cases the stored R and SciPy values are slightly above 0.05. The comparison keeps these flags, proves the boundary independently, and fails for new unexplained cases. No tolerance was relaxed. This check applies to raw p-values only.
