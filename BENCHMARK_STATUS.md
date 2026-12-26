# Benchmark status

Baseline profile and diagnostic data are saved in `benchmarks/baseline/`. The workload profiles a single Python process, including random fixture generation. It does not establish a speedup. Matched comparisons, simulations and public datasets remain to run.

The numeric checks and complete values are in `benchmarks/results/`. See the two boundary decisions in `benchmarks/PROTOCOL.md`. Preserve them in the manuscript. GOATOOLS and semantic, timing, simulation and public-data comparisons are next.

`python benchmarks/validate_semantic.py` compares five policies on seven singleton and two mixed sets. GOATOOLS 1.6.11 supplies termwise Resnik, Lin and Wang scores. Jaccard uses SciPy on an independent ancestor expansion. See `benchmarks/results/semantic.tsv` for all 225 comparisons.

Using [identified public sources](benchmarks/DATA.md), primary is_a analyses yielded 47,713 rows, 42,478 with zero study hits. Adding part_of gave 48,370 rows. All 96,083 matched GOATOOLS 1.6.11 on tested IDs, counts and decisions. Maximum raw and adjusted absolute difference was 1.5543122344752192e-15. Seven selected study–term–direction combinations were specific to is_a and 89 to the broader policy. The mitochondrial lists shared 37 overrepresented GO IDs under the primary policy. Detailed ledgers and replay summary are under `benchmarks/results/public*`. One retired yeast assignment was excluded. No claim of biological independence of these outcomes.

`python benchmarks/simulate.py` completed 5,000 independent replicates in each of nine synthetic settings plus 1,000 uniformly sampled fly studies. The matched global null at p = 0.10 had 210 vs 336 studies with at least one BH selection under two-sided vs historical inference. Six of the 1,000 fly draws had any discovery. Power declined from 0.954 to 0.579 when annotations were independently thinned by half. The two intentionally biased ascertainment designs each gave at least one spurious selection in all 5,000 replicates relative to the original biological null. Those designs violate the observed-table exchangeability assumption. See `benchmarks/results/simulation.json` for unrounded rates, MCSE and Wilson intervals.

All 140 independent child processes for the main performance comparison completed at b93c304. Seven hash seeds across 20 conditions produced one stable table digest per condition. In fresh-process API timings including population setup with member lists, the fly study pair took median 1.384 s in gokit vs 3.978 s in GOATOOLS, plant 2.452 vs 3.651 s. The API timers exclude dependency imports and parsing. Peak RSS includes them. The public CLI was faster with the warm ontology cache but warm medians were higher for two synthetic conditions and memory did not always decline. See `benchmarks/results/performance.tsv` and `performance.json` for raw observations, quartiles, validation and environment. The hardware is shared. The upstream comparison measures the old chosen-tail policy separately.

The warning-strict local test matrix covers 3.10.13 through 3.14.7 with optional columnar I/O. Coverage is 94.45% overall and 92.95–100% across six designated critical modules. The research environment uses separately pinned dependencies.

A post hoc fly analysis restricted both studies and their population to genes with any active direct annotation. Higher and lower lists retained 201 and 199 of 250 genes and the population retained 6,758 of 8,148. All 21,104 original numerator counts and term IDs matched. GOATOOLS agreed for all restricted rows. One of the 67 original signed findings, GO:0071840 in the lower list, moved from BH 0.03008 to 0.06484. No new selections. See `coverage.json` and `coverage.tsv.gz`.

The integer and rational reference matches all raw probabilities after final rounding and all adjusted decisions for the two public policies and the coverage diagnostic. Details by family are in `benchmarks/results/exact.json`. This check addresses the shared SciPy and statsmodels dependencies of the external library comparisons.

Semantic verification now records all 225 pairs at hash seeds 437, 0 and 99. The gokit column is identical for every seed. External Wang summation order accounts for changes of at most 3.33 × 10^-16 relative to the fixed seed. See `semantic_seeds.json` and `semantic_seeds.tsv`. The original unseeded reference is retained in history.

`linkage.tsv` records 940 matched average-linkage merges from 100 matrices. The comparison checks sizes and child indices exactly and dissimilarities within 10^-14. All passed.
