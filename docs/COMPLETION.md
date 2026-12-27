# Local milestone review

This index maps the nine phases and 16 completion criteria of the workspace's `GOKIT_MASTER_PLAN.md` to the local v0.2.0 release. The [work log](../WORKLOG.md) records the order of the experiments. The author retains scientific responsibility. Any public action requires explicit authorization.

| Phase | Criterion | Where to check |
|---|---|---|
| 1 | Repository and literature review | [Upstream audit](REPOSITORY_AUDIT.md), [47-test baseline](../benchmarks/baseline/coverage.txt), [literature](LITERATURE_REVIEW.md), [eight-tool comparison](COMPETITIVE_ANALYSIS.md) |
| 2 | Prioritized scope | [Development roadmap](DEVELOPMENT_ROADMAP.md) and [design decisions](../DECISIONS.md) |
| 3 | Critical defects | [Migration guide](migration.rst), [versioned annotation checks](../benchmarks/results/readers.json), [graph tests](../tests/test_graph_policy.py), [inference tests](../tests/test_exact_inference.py) |
| 3 | Independent statistics | [SciPy, statsmodels and R](../benchmarks/results/numeric.json), [integer enumeration](../benchmarks/results/exact.json), [semantic similarities](../benchmarks/results/semantic.tsv) |
| 4 | Publication-oriented improvements | [Commands](advanced/index.rst), [example](../examples/mini/), [evidence paths](../benchmarks/results/paths.tsv), [replay challenge](../benchmarks/results/traceability.json), [hierarchical comparisons](../benchmarks/results/linkage.tsv) |
| 5–6 | Computational benchmarks | [Before](../benchmarks/baseline/profile_workflow.json) and [after](../benchmarks/results/profile_workflow.json) profiles, [times and memory](../paper/tables/S6_performance.tsv), [workload sizes](../paper/tables/S7_workloads.tsv), [repeat measurements](../benchmarks/replication/) |
| 6 | Fair comparative analyses | [Matched protocol](../benchmarks/PROTOCOL.md), [GOATOOLS agreement](../benchmarks/results/public.json), [sensitivity to edges](../paper/tables/S2_edges.tsv), [paired simulations](../paper/tables/S5b_paired.tsv) |
| 6 | Biological applications | [Public data and selection](../benchmarks/DATA.md), [five study lists](../paper/tables/S1_studies.tsv), [fly sensitivity](../paper/tables/S3_fly.tsv), [reconstructed results](../paper/tables/S4_replay.tsv) |
| 7 | Automated tests | [Five-version matrix](../benchmarks/results/tests.tsv), [reference checks](../paper/scripts/test_semantic_check.py), [release checksums](../paper/scripts/test_release.py), [CI configuration](../.github/workflows/ci.yml), [release checks](RELEASE.md) |
| 7 | Documentation and tutorial | [Getting started](../README.md), [walkthrough](tutorial.rst), [mathematical methods](methods.rst), [API](api.rst), [troubleshooting](frequently_asked_questions/index.rst), [change log](change_log/index.rst), [citation](../CITATION.cff) |
| 8 | Figures and tables | [Figure sources and formats](../paper/figures/README.md), [workbook](../paper/tables/gokit-tables.xlsx), [source tables](../paper/tables/), [supplementary methods](../paper/supplementary/README.md), [graphical abstract](../paper/figures/Graphical_abstract.png), [supplement](../paper/supplementary/Supplementary_material.pdf) |
| 8 | Complete short methods manuscript | [Reader PDF](../paper/manuscript.pdf), [editable DOCX](../paper/manuscript.docx), [Markdown](../paper/manuscript.md), [LaTeX](../paper/manuscript.tex), [preprint plan](../paper/VENUE.md) |
| 8 | Citation and quantitative verification | [Bibliography audit](../paper/REFERENCE_AUDIT.md), [citations](../paper/results/citations.tsv), [quantitative ledger](../paper/results/claims.tsv), [typeset numbers](../paper/results/manuscript_values.tsv) |
| 8–9 | Clean reconstruction | [Single-command instructions](../paper/README.md), [verification record](../paper/results/REPRODUCTION.md) and [reference drift experiment](../benchmarks/replication/README.md) |
| 9 | Critical review | [Biology, statistics, software and manuscript assessment](CRITICAL_REVIEW.md) |
| 9 | Limits and future work | [Known issues](../KNOWN_ISSUES.md), [roadmap](DEVELOPMENT_ROADMAP.md), [preprint and human review requirements](../paper/VENUE.md) |

## Quick independent checks

Run `bash examples/mini/run.sh` after installation. Inspect `benchmark_results/tutorial/assembly.json` for eight observed study hits, 1.6 expected hits and the status `replayed`. With the pinned research dependencies, `python paper/scripts/reproduce.py` regenerates the quantitative paper. The command uses an isolated results directory and refuses a discrepant scientific record. A new performance run is optional because observed timing data depend on the machine.
