# Reconstructing the gokit v0.2.0 preprint

## Release verification

The software build is `a1f0304e2e7c65f2f1943550ed466f4da327041e`. The [release record](release.json) specifies the exact source and wheel hashes. The annotated tag also includes the article and study records. The release-verification script checks each of 50 source inputs and each installed Python module. These checks use a local package, without consulting a package registry.

Two fresh environments on 27 December 2026 UTC tested the two distributions. They used one Linux x86-64 workstation, CPython 3.10.13, R 4.3.3, Pandoc 3.1.3, Tectonic 0.17.0 and the [pinned Python dependencies](../../benchmarks/requirements.txt). Both passed dependency checks. All ten source files were taken from the checksum-verified local cache. Numerical libraries used one thread. The elapsed-time and memory observations refer to the same host, an AMD Ryzen Threadripper PRO 7995WX.

| Installation | Scope | Findings |
|---|---|---|
| Wheel, Git checkout at `a1f0304` | Repeat the development analyses and time v0.2.0 | The [transition record](../../benchmarks/replication/v0.2.0/version_check.tsv) shows 18 identical files. Two JSON files changed only in the reported software version. The 140 release trial results matched prior hashes within workload and mode. |
| Source distribution, clean extraction at `f74bd3590c90569f55c25aa9fb8c5b36cab02262` | Run `python paper/scripts/reproduce.py --offline` without Git history | The [comparison](verification.tsv) shows all primary results unchanged. Of 20 scientific files, 18 matched exactly and two contain the verified auxiliary reference variation described below. All 34 regenerated outputs matched their SHA-256 digests. |

## What matched

The [driver](../scripts/reproduce.py) recomputed statistical tests and corrections, semantic comparisons and linkage, annotation parsing, the graph and memberships, public analyses and replay, coverage sensitivity, independent integer enumeration and simulations. It compares gzip files after decompression. Base R independently recovered the 19 simulation summaries and four paired contrasts. The workbook check compared 2,651 data cells to ten source tables.

All gokit values matched. Six GOATOOLS Wang reference values for seed 0 changed by at most 3.33 × 10⁻¹⁶ in the source-distribution run. This affected the auxiliary seed TSV and derived JSON. Its [six-row difference record](../../benchmarks/replication/seed_zero/reference_drift.tsv) was byte-identical to the earlier result from an independent development checkout. The primary seed and all decisions remained identical. The [summation-order check](../../benchmarks/replication/README.md) bounds this specific variation. The driver rejects other changes. The published figures and files use the original observations.

The four retained files in the comparison are measurements of time, memory and profiling, and the five-interpreter test matrix. The stored comparison quotes four blank cells as `""` to avoid trailing tabs. All parsed cells were checked against the fresh file. [Table S8](../tables/S8_replication.tsv) summarizes 560 processes across four series. A run with `--remeasure` from a Git checkout containing the upstream revision creates a separate timing record.

## Verify the exports

After following [the instructions](../README.md), run the following from the research tree.

```bash
sha256sum --check paper/results/rebuilt_files.sha256
```

The [digest file](rebuilt_files.sha256) covers four article formats, twelve numbered figure files, three graphical abstract files, two supplementary document files, ten tab-delimited tables, one workbook and two quantitative ledgers. Rendering can vary with the local fonts and typesetting tools. The standalone LaTeX sources also produced the same reader PDF when compiled with `SOURCE_DATE_EPOCH=1798243200 tectonic --untrusted --only-cached manuscript.tex` and the study fonts.

## Prior development checks

Three clean runs on 26 December 2026 used the previous development identifier 0.2.0.dev0. They establish the history of the auxiliary reference check. Their timing and software version fields predate the release.

| Revision | Material | Scientific files with identical digests |
|---|---|---|
| `61c290f` | Source ZIP with fresh downloads of all six biological files and four annotation fixtures | 20 of 20 |
| `590917b` | Git clone with cached inputs and a [secondary reference change](development/verification_seed_zero.tsv) | 18 of 20 |
| `87cf8c9` | Source ZIP with cached inputs and [original workbook comparison](development/verification.tsv) | 20 of 20 |

These runs establish reproducibility in fresh environments on the same machine. Independent assessment on other systems remains useful.
