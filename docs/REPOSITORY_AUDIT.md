# Repository audit at 05ab697

This document records the starting state on 26 December 2026. Follow the [roadmap](DEVELOPMENT_ROADMAP.md) and [work log](../WORKLOG.md) for changes after the audit.

## Source and reproducibility

[Upstream main](https://github.com/JLSteenwyk/gokit/tree/05ab697d18b13b410a650d895ecebbf68af8f9a3) had 41 commits. Tags v0.1.2, .3, .5, .6 and .7 were present. [PyPI 0.1.7](https://pypi.org/project/gokit/0.1.7/) and `pyproject.toml` agreed. The module declared 0.1.5, also written into manifests. The [GitHub releases endpoint](https://api.github.com/repos/JLSteenwyk/gokit/releases) listed .2, .3, .5 and .6. [All issues](https://api.github.com/repos/JLSteenwyk/gokit/issues?state=all&per_page=100) contained one open [pull request on Fisher runtime](https://github.com/JLSteenwyk/gokit/pull/1) and no standalone issues. That proposal targets the original one-sided tails. Its reported timings are external observations.

The MIT-licensed package uses Hatchling, Python 3.10+, matplotlib, pypubfigs and NetworkX. PyArrow is optional. CI tests Python 3.10–3.13, runs Ruff, collects coverage on 3.11, builds Sphinx documentation and exercises two plot commands. The implementation plan marks benchmarking as complete but the checkout has a gate checker and static timings without a workload generator or benchmark CI job. Website builds are tracked in the tree. Build into a separate directory to avoid changing generated pages during review.

A clean, editable dev install passed Ruff and [47 tests with 82% statement coverage](../benchmarks/baseline/coverage.txt). [Offline characterization](../benchmarks/baseline/audit.json) reproduced the earlier handoff exactly. To repeat, use a separate worktree at the audited revision with Python 3.10.13 and SciPy 1.15.3. Install `.[dev]` there and run the current branch's `benchmarks/baseline/probe_gokit.py` with that interpreter. The script observes behavior, so a clean exit alone is insufficient.

## Path from input to result

| Component | Baseline behavior | Implication |
|---|---|---|
| `cli/main.py`, `cli/aliases.py` | Six subcommands. Console aliases ignore process arguments when called without an explicit list. | Exercise actual installed entry points. |
| `io/study.py`, `core/idnorm.py` | Deduplicates lines into sets. Integer mode can discard nonnumeric IDs. The engine silently intersects study and population. | Record losses, collisions and the effective sampling frame before testing. |
| `io/assoc.py` | GAF ignores the negation field. GPAD uses column 2 as the gene for every version. A fixture labelled 2.0 has the older split layout. gene2go ignores qualifiers. | One positive A and one negated B yielded A and B in GAF and only `NOT` in GPAD 2.0. Exclude negative evidence per annotation. |
| `io/obo.py`, `cache/obo_cache.py` | Reads GO namespaces and only `is_a` edges. The recursive closure lacks cycle detection. The cache key is the OBO digest. | Explicit relationship selections have no effect. Names, alternative IDs and obsolete records are lost. |
| `core/enrichment.py` | Reuses population counts. `over` tests only terms seen in the study. `both` picks a tail from the observed count. | Family size and rejection probability can depend on the observed direction. |
| `core/stats.py` | Inclusive left and right hypergeometric sums. BH, BY, Holm, Bonferroni or raw probabilities. | Check the entire eligible p-value vector against independent calculations. |
| `core/semantic.py` | Ancestor-expanded sets for every metric. Natural-log information content, highest common information, constant 0.8 Wang edges and equal weighting of directional averages. | Primary term pairs mix with ancestors. Ties depend on set iteration. Empty pairs score one. Nonpropagated frequencies can break the information hierarchy. |
| `cli/enrich.py` | Parses, normalizes, propagates, calls the runner, compares studies and writes reports in one long routine. `validate` checks paths. Dry runs skip parsing. | Move shared decisions into testable preparation code. Reject ineffective settings. |
| `core/manifest.py` | Hashes batch list but omits its member files. Many options appear only in display notes or nowhere. Writes before outputs succeed. | An edited study can escape detection. Output rows are not bound to the manifest. |
| `report/` | TSV has six significant digits. Combined JSONL and Parquet lose member lists. The reporting command may fail to find the prefix manifest. | Preserve full precision for reproducible thresholds. Explain from verified results and source evidence. |
| Plots, help and examples | Bar, direction summary and semantic network exist. `explain` prints a placeholder. | Show counts and measured effects alongside significance. Avoid interpreting depletion as evolutionary selection. |

## Two diagnostic calculations

With six annotated genes among twelve and a four-gene study, the numbers of equiprobable subsets yielding 0, 1, 2, 3 or 4 hits are 15, 120, 225, 120 and 15. At four hits the selected tail gives 15/495. The probability-ordered [two-sided Fisher calculation](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.stats.fisher_exact.html) gives 30/495. At 0.05 the former rejects 30 of the 495 possible draws, while the latter rejects none. The example concerns one fixed margin configuration.

The [pre-change profile](../benchmarks/baseline/profile.txt) used 3,000 genes, 1,000 terms, eight terms per gene and three studies of size 240. Of 6.612 profiled seconds, 5.223 were spent in 104,271 binomial coefficient calls. Profiling overhead and random input generation are included. Use matched workloads outside the profiler to measure changes.
