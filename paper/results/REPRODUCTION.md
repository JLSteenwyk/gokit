# Clean reconstruction record

On 26 December 2026, three fresh installations of the local research branch ran the [reconstruction command](../README.md). Each started in a separate directory with a new Python environment and empty analysis directory. All three used the same host and research dependencies. The [software source](../../src/gokit/) last changed at `6afff5a`. The analysis, manuscript, export checks and workbook in this delivery correspond to `87cf8c9da33ee943325de60c7ce51fe962216ba8`. Later commits update review records and the offline documentation.

| Revision | Starting material | Scientific files with identical SHA-256 | Outcome |
|---|---|---:|---|
| `61c290f` | Source ZIP with fresh downloads of six data files and four reader fixtures | 20 of 20 | The first export matched all 46 tracked files under `paper/` at that revision. |
| `590917b` | Clean Git clone with cached inputs and the revised Word footer | 18 of 20 | Six secondary reference values changed. The [comparison](verification_seed_zero.tsv) passed and Git reported a clean working tree. |
| `87cf8c9` | Source ZIP, cached inputs, revised Word copy and table workbook | 20 of 20 | The [comparison](verification.tsv) passed. All 49 files under `paper/` matched, including the 29 generated outputs. |

All runs used the [pinned Python dependencies](../../benchmarks/requirements.txt), CPython 3.10.13, R 4.3.3, Pandoc 3.1.3 and Tectonic 0.17.0 on one Linux x86-64 workstation with an AMD Ryzen Threadripper PRO 7995WX. The first environment used pip. The other two used uv and its dependency check. The cached runs used `--offline`, validated the input file checksums and reused local TeX resources. These tests establish local reproducibility in clean environments on a single machine. They do not establish portability of floating-point calculations or document rendering to other systems.

## What matched

The [driver](../scripts/reproduce.py) recomputed the reference statistics, term similarity and linkage, annotation parsing, public graph and memberships, enrichment tests and replay, coverage sensitivity, independent integer enumeration and simulations. It checks uncompressed contents for gzip files. All primary comparisons and all gokit values matched in each run. Base R separately verified the 19 simulation summaries and four paired contrasts.

The six differences in the second run were confined to GOATOOLS Wang scores for hash seed 0. The maximum absolute change was 3.33 × 10⁻¹⁶. Both the seed table and its derived summary changed. The [affected values](../../benchmarks/replication/seed_zero/reference_drift.tsv) matched the previously observed differences documented in the [summation order investigation](../../benchmarks/replication/README.md). The comparison code checks each changed entry and requires the primary seed and all gokit results to match exactly. Neither ZIP reconstruction produced a secondary reference difference.

Four files in each comparison record are retained observations. They contain the two performance records, the CPU profile and the interpreter matrix. The default command does not remeasure these observations. The saved TSV copies quote the four empty final fields as `""`. All parsed cells match the original comparison files. The [timing analysis](../tables/S8_replication.tsv) uses 420 processes from three separately measured series. Use `--remeasure` from a Git checkout with the upstream history to add a separate timing run.

## Verify the exports

After running `python paper/scripts/reproduce.py` in the specified environment, check the [output digests](rebuilt_files.sha256) from the repository root.

```bash
sha256sum --check paper/results/rebuilt_files.sha256
```

These hashes cover four forms of the article, 12 figure files, ten tab-delimited tables, the workbook and the two quantitative ledgers. A change to a local font or typesetting dependency can change a rendered file. Inspect the scientific comparison separately from the file-format checks.
