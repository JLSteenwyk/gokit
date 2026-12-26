# Benchmark status

Baseline profile and diagnostic data are saved in `benchmarks/baseline/`. The workload profiles a single Python process, including random fixture generation. It does not establish a speedup. Matched comparisons, simulations and public datasets remain to run.

The numeric checks and complete values are in `benchmarks/results/`. See the two boundary decisions in `benchmarks/PROTOCOL.md`. Preserve them in the manuscript. GOATOOLS and semantic, timing, simulation and public-data comparisons are next.

`python benchmarks/validate_semantic.py` compares five policies on seven singleton and two mixed sets. GOATOOLS 1.6.11 supplies termwise Resnik, Lin and Wang scores. Jaccard uses SciPy on an independent ancestor expansion. See `benchmarks/results/semantic.tsv` for all 225 comparisons.
