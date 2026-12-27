# Validation and performance experiments

Read [PROTOCOL.md](PROTOCOL.md) for definitions, prespecified tolerances and identified follow-ups. [DATA.md](DATA.md) covers source versions, transformations and reuse. All commands below run from the repository root in the [research environment](../paper/README.md). Most user installations need only the gokit wheel. The research dependencies are separate.

## Run the entire study

```bash
python paper/scripts/reproduce.py
```

The driver creates an isolated work directory, repeats the reference calculations, prepares the public inputs, evaluates propagation and coverage changes, replays terms, enumerates probabilities and repeats the simulations. It verifies the saved results with a documented [reference rounding check](replication/README.md) and regenerates the article including [the figures and graphical abstract](publication_figures.py) and [supplement](../paper/supplementary/Supplementary_material.pdf). For a cached run without document generation use `python paper/scripts/reproduce.py --offline --analysis-only`.

## Run individual experiments

For manual exploration keep scratch output away from the recorded experiments. The commands below use Bash.

```bash
mkdir -p benchmark_results
export GOKIT_DOWNLOADS="$PWD/benchmark_results/downloads"
export GOKIT_BENCH_WORK="$(mktemp -d "$PWD/benchmark_results/manual-XXXXXXXX")"
export GOKIT_BENCH_RESULTS="$GOKIT_BENCH_WORK/results"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export PYTHONHASHSEED=437 MPLBACKEND=Agg
python benchmarks/validate_numeric.py --out "$GOKIT_BENCH_RESULTS"
python benchmarks/validate_semantic.py --out "$GOKIT_BENCH_RESULTS"
python benchmarks/validate_clusters.py
python benchmarks/validate_readers.py
python benchmarks/prepare_public.py
python benchmarks/run_public.py
python benchmarks/coverage_sensitivity.py
python benchmarks/validate_replay.py
python benchmarks/audit_exact.py
python benchmarks/simulate.py
Rscript --vanilla benchmarks/check_simulation.R "$GOKIT_BENCH_RESULTS/simulation.tsv.gz" paper/tables
```

Use the generated fly batch to inspect the principal example directly. The explanation includes the family size and original files are required for replay.

```bash
gokit explain --run "$GOKIT_BENCH_WORK/runs/isa/fly" \
  --study-id higher --go-id GO:0032991 --json > "$GOKIT_BENCH_WORK/fly-replay.json"
```

The study file consists of 250 unique genes. The term has 22 hits, including two direct assignments. The independently verified [witness paths](results/paths.tsv) also contain inherited hits to a specific target in each of the four other lists.

## Timing and profiling

```bash
python benchmarks/run_performance.py --smoke --reps 2
python benchmarks/run_performance.py --out "$GOKIT_BENCH_WORK/timings-full"
python benchmarks/profile_workflow.py --out "$GOKIT_BENCH_WORK/stages.json"
```

The short smoke test exercises the current CLI and result identity on synthetic data. The full run requires Linux, the public comparisons above and a checkout containing Git object `05ab697d18b13b410a650d895ecebbf68af8f9a3` for a separate historical comparison. Read the harness before changing a workload. Each process writes its full result and measurement. A digest or count discrepancy fails validation. The profile uses instrumentation and runs separately from the timed processes. See [the pre-optimization trace](baseline/profile_workflow.json) and [the later profile](results/profile_workflow.json). The top-level `baseline.json`, `gate_config.json` and `tools/check_benchmark.py` came from upstream and describe an older workload. They are excluded from the paper and current smoke test.

## Evidence directory

| Files under `results/` | Observations |
|---|---|
| `fisher.tsv`, `corrections.tsv`, `numeric.json` | Per-engine probabilities and errors, threshold flags and R version. The grid repeats two worked tables. |
| `semantic.tsv`, `semantic_seeds.*`, `semantic.json` | All five metric/policy combinations on nine sets, reference sensitivity to three interpreter hash orders. |
| `readers.json` | External GAF and GPAD excerpts checked against GOATOOLS and separate controls for negation. |
| `linkage.tsv` | Average-linkage child indices, sizes and heights for 100 test matrices with SciPy reference heights. |
| `public_inputs.json`, `public.tsv.gz`, `public.json` | Derived input hashes, matching margins and unrounded gokit and reference values, selected identifiers, GO evidence and relation policies. |
| `coverage.tsv.gz`, `coverage.json`, `exact.json` | Restricted fly denominators, all rows and independent integer enumeration with rational BH. |
| `public_replay.json`, `paths.tsv`, `traceability.json` | Checked gene and term evidence for five results and a changed-study experiment. |
| `simulation.tsv.gz`, `simulation.json` | Per-replicate losses and discoveries with uncertainty. Read gzip files by streaming from `gzip.open` or `zcat`. |
| `performance.tsv`, `performance.json`, `profile_workflow.json` | Raw trials, component times, effective sizes, SHA-256 digests, settings, host and version details. |
| `tests.tsv` | Measured local versions, passing tests, skips and coverage. |

The [baseline audit](../docs/REPOSITORY_AUDIT.md) documents the starting revision. The [analysis tables](../paper/tables/) and [supporting notes](../paper/supplementary/README.md) distinguish measured facts, model assumptions and demonstrations.
