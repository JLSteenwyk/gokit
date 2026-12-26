# Benchmark status

Baseline profile and diagnostic data are saved in `benchmarks/baseline/`. The workload profiles a single Python process, including random fixture generation. It does not establish a speedup. Matched comparisons, simulations and public datasets remain to run.

The numeric checks and complete values are in `benchmarks/results/`. See the two boundary decisions in `benchmarks/PROTOCOL.md`. Preserve them in the manuscript. GOATOOLS and semantic, timing, simulation and public-data comparisons are next.

`python benchmarks/validate_semantic.py` compares five policies on seven singleton and two mixed sets. GOATOOLS 1.6.11 supplies termwise Resnik, Lin and Wang scores. Jaccard uses SciPy on an independent ancestor expansion. See `benchmarks/results/semantic.tsv` for all 225 comparisons.

Using [identified public sources](benchmarks/DATA.md), primary is_a analyses yielded 47,713 rows, 42,478 with zero study hits. Adding part_of gave 48,370 rows. All 96,083 matched GOATOOLS 1.6.11 on tested IDs, counts and decisions. Maximum raw and adjusted absolute difference was 1.5543122344752192e-15. Seven selected study–term–direction combinations were specific to is_a and 89 to the broader policy. The mitochondrial lists shared 37 overrepresented GO IDs under the primary policy. Detailed ledgers and replay summary are under `benchmarks/results/public*`. One retired yeast assignment was excluded. No claim of biological independence of these outcomes.
