# Reproducing the gokit v0.2.0 preprint

Read the [technical note](manuscript.pdf), [supplement](supplementary/Supplementary_material.pdf) and [graphical abstract](figures/Graphical_abstract.png). Editable sources include [Word](manuscript.docx), [Markdown](manuscript.md), [LaTeX](manuscript.tex) and [BibTeX](references.bib). See [the posting plan](VENUE.md) for the scope of the author review. The [release record](results/release.json) fixes the package revision, archive hashes and software files. The article cites **v0.2.0**.

## Rebuild from the repository root

The tested research environment is Linux x86-64, CPython 3.10.13, R 4.3.3 with base stats, Pandoc 3.1.3 and Tectonic 0.17.0. The numerical check uses the installed reference engines. It requires exact matches except for a narrowly defined variation in the secondary GOATOOLS Wang test explained below. Other versions, platforms or math libraries may change the last bits of reference calculations or the recorded version strings. For identical typography, provide Arial, Lato, Liberation Serif and DejaVu Sans Mono locally. The figure renderer and LaTeX template have fallbacks. No font files are supplied.

After installing R with `Rscript`, Pandoc and Tectonic on the executable path, make an isolated Python environment. These commands assume `python3.10` is the intended interpreter. From the supplementary ZIP, enter the `gokit/` research directory next to `software/`. In a checkout of the v0.2.0 tag, use `.` instead of the archive argument on the install line.

```bash
python3.10 -m venv .venv
. .venv/bin/activate
python -m pip install -r benchmarks/requirements.txt ../software/gokit-0.2.0.tar.gz
python -m pip check
```

**One command regenerates the quantitative analysis, figures, tables and manuscript.**

```bash
python paper/scripts/reproduce.py
```

The driver verifies the software inputs, installed modules and [comparison with the earlier build](../benchmarks/replication/v0.2.0/version_check.tsv) before starting. The first run downloads the six [biological data files](../benchmarks/sources.json), four [reader test files](../benchmarks/reader_sources.json) and, as needed, TeX resources. Allow space for temporary SQLite databases and analysis outputs. Keep the working directory writable. Source archives remain under `benchmark_results/downloads/`. Set `GOKIT_DOWNLOADS` before running to use a different verified cache. Each run has a new scratch directory printed at startup. Its `verification.tsv` includes digests and match status for each file. A failed comparison leaves the regenerated data in place for investigation. The recorded results in `benchmarks/results/` remain untouched.

| Option | Behavior |
|---|---|
| `--offline` | Require cached source files and TeX resources. The study uses its local cache. |
| `--analysis-only` | Run all scientific comparisons and re-aggregate the tables. Skip typesetting and figures. |
| `--render-only` | Recompute summaries and render the article from the existing observations. Use with `--offline` for a fast check. |
| `--remeasure` | Also execute seven new timing blocks under the run's `timings/` directory. Requires Linux and Git history including the upstream baseline. |

The full command verifies 20 regenerated files, reading gzip files uncompressed. Eighteen must match their recorded digests. The two auxiliary seed files also require identical gokit scores and identical primary values. Only the GOATOOLS Wang reference in the two secondary seeds may vary by up to 2 × 10⁻¹⁵ in absolute value. Every difference is logged in `reference_drift.tsv`. The driver verifies the seed summaries and their hashes independently and reports how many files matched exactly. See the [diagnostic and safeguards](../benchmarks/replication/README.md). Base R also checks the simulation table and paired differences using the fresh observations.

The command rebuilds the tables and figures from these matched observations and the original timing trials. Observed execution times, profiling measurements and the five-interpreter matrix are experimental records. Their summaries are checked against the records. Fresh time measurements remain separate because host load and hardware differ. See [benchmark instructions](../benchmarks/README.md) for repetition and [release checks](../docs/RELEASE.md) for the interpreter matrix.

The [clean reconstruction record](results/REPRODUCTION.md) includes digests for all 34 generated outputs and both observed outcomes of the secondary reference comparison.

## Inspect and revise

- [The workbook](tables/gokit-tables.xlsx) contains a linked contents page and ten filterable tables. The [workbook script](scripts/workbook.py) verifies all data cells using a second spreadsheet library. Tab-delimited sources remain authoritative for full precision. Use `python paper/scripts/workbook.py` to assemble just this file.

- [File consistency checks](scripts/check_exports.py) compare the displayed Word cells to Table 1, the embedded images to the generated PNGs, the equation and page fields to their expected structures and the TIFF metadata to the export settings. If Poppler utilities are on the path, the script also checks PDF font embedding and inspects text in the reading copy. Run `python paper/scripts/check_exports.py` to repeat these checks without rendering.

- [Supporting methods and tables](supplementary/README.md) explain parameter choices, limitations and column definitions. The [figure guide](figures/README.md) links the graphics to their data.
- [Numerical source ledger](results/claims.tsv) maps the variables to observations and operations. [Rendered values](results/manuscript_values.tsv) retains their order and rounding. The equations, thresholds, versions and design constants are specified in [the protocol](../benchmarks/PROTOCOL.md), [data inventory](../benchmarks/DATA.md) and linked scripts.
- [Citation audit](REFERENCE_AUDIT.md) and [reference ledger](results/citations.tsv) identify primary sources, verification steps and metadata exceptions. `python paper/scripts/verify_references.py --refresh` checks the 33 registered DOIs and 18 MEDLINE records online.
- Edit [the manuscript template](scripts/manuscript.md.in), [numbered reference style](scripts/numbered.csl), [reader template](scripts/reader.tex.in) or [figure code](../benchmarks/publication_figures.py). Generated manuscripts and tables are replaced on each build. The style uses citation order. The Word copy includes native equations, a native table and page numbers. The reading PDF condenses the text and integrates the figures.
- The main driver calls [the evidence checks](scripts/evidence.py), [figure entry point](scripts/figures.py), [document renderer](scripts/render.py), [Word formatting](scripts/review_copy.py) and [supplement renderer](scripts/supplement.py). A fixed 26 December 2026 source timestamp removes run-clock metadata. The author confirmed the declarations for this study. Final scientific and editorial review is still required. All builds are local.
