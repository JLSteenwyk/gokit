# Replication diagnostics

## Variation in the external Wang implementation

A clean run at `ab6b67f` produced six changed GOATOOLS Wang references for seed 0, all involving study 4 or its mixed set and the graph with the extra `part_of` edge. They differed from the original seed-0 entries by at most 3.33 × 10⁻¹⁶. All 225 gokit values matched exactly in each of three seeds, as did the entire primary comparison. The first strict digest check stopped. The original [seed table](../results/semantic_seeds.tsv), [new table](seed_zero/semantic_seeds.tsv), [recomputed summaries](seed_zero/semantic_seeds.json) and [six differences](seed_zero/reference_drift.tsv) are available for inspection.

The [diagnostic](../check_wang_order.py) creates 100 copies of the same seven-node graph while retaining the earlier objects. It reads GOATOOLS' ancestor contributions and order of the common identifiers on the self-comparison of term 4. Compare the library score with direct addition in that order and with accurate summation via `math.fsum`. It does not change the library's implementation or the test graph.

```bash
PYTHONHASHSEED=0 python benchmarks/check_wang_order.py
python -m unittest discover -s paper/scripts -p 'test_*.py'
```

In the [recorded experiment](seed_zero/wang_order.tsv), the contributions were identical. Two orders yielded either 1.0 or 0.9999999999999997. Direct summation reproduced every library value. Accurate summation returned 1.0 throughout. Allocation and iteration order can vary. The exact frequencies of the two outcomes need not recur. The recorded observations in this folder are retained.

The [reproduction driver](../../paper/scripts/reproduce.py) still compares primary studies, graph policies, test probabilities, adjusted values and the primary semantic comparison exactly under the pinned environment. The [auxiliary check](../../paper/scripts/semantic_check.py) requires all of the following.

1. The same 225 keys per seed in the same order. Identical gokit scores within and across runs. The primary ledger at seed 437 matches byte for byte.
2. Unchanged reference values outside Wang and secondary seeds 0 and 99. Every recalculated absolute error agrees with its input pair. Every reference score remains within the original 2 × 10⁻¹² tolerance of gokit.
3. Any auxiliary reference drift is at most 2 × 10⁻¹⁵. This follow-up bound is a thousand times tighter than the original agreement criterion. It applies to this seven-node test. A changed score in any other category stops reproduction.
4. Each recorded and regenerated seed report is derived again from the corresponding raw rows, including the SHA-256 digest of each seed table. The driver records variations in `reference_drift.tsv` and labels the comparison in `verification.tsv`. It never rounds the original files to force equality.

## Performance series

The [timing protocol](../PROTOCOL.md#review-stage-timing-replication) defines three series. Each uses a matched design of 20 conditions measured in seven randomized blocks. The article uses the series collected on the final inference implementation. The [initial](initial/) and [review](review/) files preserve earlier observations. Process load, individual measurements and revisions are recorded. Do not pool these series or attribute timing differences between revisions to a particular change. The host was shared.

| Series | Source revision | Slower with saved cache | Fly API, gokit / GOATOOLS | Plant API, gokit / GOATOOLS |
|---|---|---|---:|---:|
| Initial | `b93c304` | Batch, medium | 1.38 / 3.98 s | 2.45 / 3.65 s |
| Review | `5e4edd3` | Batch | 1.25 / 3.32 s | 1.86 / 3.31 s |
| Final | `ab6b67f` | Batch, branched, small | 1.36 / 3.40 s | 1.96 / 3.54 s |

Values are medians from the two APIs returning gene members. [S8 Table](../../paper/tables/S8_replication.tsv) reports quartiles, throughput, peak RSS and load for every condition. The [evidence script](../../paper/scripts/evidence.py) checks all three raw tables and machine records, verifies the shared design and recomputes the quartiles. The output hash of each condition matched across 21 trials. Only the final series contributes to Fig 3 and S6. The 0.1.7 workload uses the historical test at both revisions and is separate from the public-dataset comparison.
