# Benchmark status

The [validation protocol](benchmarks/PROTOCOL.md) distinguishes the planned analyses from post hoc checks. [Reconstruction](paper/README.md) regenerates the paper and verifies the observations. See [the inventory](benchmarks/README.md) for scripts and raw files. Unless specified, the decision threshold is inclusive at 0.05.

## Summary of checks

| Question | Result | Evidence |
|---|---|---|
| Does the corrected inference agree with independent calculations? | 6,978 Fisher outputs and 5,805 adjustments per reference met tolerance. Two one-sided decisions were affected by reference rounding at exactly 1/20. All adjusted decisions agreed. | [R, SciPy and statsmodels](benchmarks/results/numeric.json) |
| Are biological counts comparable? | 96,083 study–term comparisons matched GOATOOLS 1.6.11 in tested IDs, counts and decisions. The maximum absolute raw or adjusted discrepancy was 1.55 × 10⁻¹⁵. | [Row-level values](benchmarks/results/public.tsv.gz) and [summary](benchmarks/results/public.json) |
| Does the result depend on one numerical library? | Independent enumeration of 396,248 support points for 3,328 distinct margins matched all 117,187 rounded raw probabilities and rational BH decisions. The largest adjusted discrepancy was 1.11 × 10⁻¹⁶. | [Exact audit](benchmarks/results/exact.json) |
| What changes with edge policy? | Adding `part_of` changed 47,713 tests to 48,370 and 452 signed selections to 534. Seven were lost and 89 gained. Of 42,478 primary zero-hit terms, 25 were significant deficits. | [Study results](paper/tables/S1_studies.tsv) and [edge sensitivity](paper/tables/S2_edges.tsv) |
| How does coverage affect conclusions? | Post hoc restriction to annotated fly genes retained 66 of 67 signed findings. GO:0071840 in the lower list crossed the threshold. | [Coverage data](benchmarks/results/coverage.json) |
| Do input fields and the ontology support the declared counts? | External reader checks matched 1,436 distinct positive pairs. Negatives alone contributed no hits. Replay and independent traversal verified 240 hits and 41 nonempty paths. Replacing one unannotated gene preserved all 21,104 fly result rows and invalidated the input digest. | [Readers](benchmarks/results/readers.json), [paths](benchmarks/results/paths.tsv), [substitution](benchmarks/results/traceability.json) |
| Are semantic and study clustering calculations stable? | 225 comparisons, five metric and edge combinations, three hash seeds. Identical gokit scores. Secondary reference variation is retained. SciPy agreed on 940 merges across 100 matrices. | [Semantic audit](benchmarks/replication/README.md) and [linkage](benchmarks/results/linkage.tsv) |

## Simulated sampling

Nine designs each used 5,000 replicates and both rules on the same draws. Another 1,000 eligible fly lists used the current rule. The [91,000 study–rule outcomes](benchmarks/results/simulation.tsv.gz) underlie [S5](paper/tables/S5_simulations.tsv) and [S5b](paper/tables/S5b_paired.tsv). Base R verified the group statistics, Wilson intervals and paired Monte Carlo standard errors.

- At 10% global null annotation probability, the probability of at least one BH discovery was 4.20% with probability ordering and 6.72% with a selected tail. The paired excess was 2.52 percentage points with Monte Carlo SE 0.22.
- Six of 1,000 uniformly sampled fly lists had a discovery. These trials use a fixed graph with overlapping memberships.
- Removing half of annotations at random reduced mean sensitivity from 95.412% to 57.924% for five planted signals. Study-only annotation loss and inclusion of low-coverage ineligible genes produced discoveries in every replicate. Those designs violate exchangeability relative to the original null.

## Performance

The [initial CPU profile](benchmarks/baseline/profile.txt) motivated integer recurrences and bounded reuse. Profiles remain separate from uninstrumented measurements. All four series use seven randomized blocks of 20 fresh processes on one shared Linux host. All 560 measurements and their output checks are retained in [the replication record](benchmarks/replication/README.md). Every workload and mode produced a consistent result hash. The preprint uses [the 140 v0.2.0 trials](benchmarks/results/performance.tsv) for its primary estimates.

Membership-returning API medians were 1.07 s for gokit and 3.56 s for GOATOOLS on fly, and 2.69 s and 4.38 s on plant. Median peak resident memory on fly was 116 and 297 MiB, respectively. Imports and graph construction precede the API timer. CLI timing includes them. The longest CLI trial took 24.04 s wall time and 3.94 s CPU time. Cache reuse increased the CLI median in one of six workloads in the release series. Cache ordering changed in four workloads across series. Shared machine use and differences in returned objects limit generalization. See the [measurement definitions](paper/supplementary/README.md) and [all four series](paper/tables/S8_replication.tsv).
