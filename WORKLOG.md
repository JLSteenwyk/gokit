# Work log

## 2026-12-26 · Reference checkout

- Cloned JLSteenwyk/gokit into `gokit/`. Recorded upstream revision `05ab697d18b13b410a650d895ecebbf68af8f9a3` and inspected tags, GitHub releases, all issues and pull requests, docs, CI, tests and implementation.
- Ran `uv venv --python 3.10 .venv`, activated the environment, then `uv pip install -e '.[dev]' scipy==1.15.3 statsmodels`. Ruff passed. `python -m pytest -ra --cov=src/gokit --cov-report=term-missing` passed 47 tests on Python 3.10.13 with 82% statement coverage. See `benchmarks/baseline/coverage.txt`.
- `python benchmarks/baseline/probe_gokit.py` reproduced the preliminary JSON byte for byte. `python benchmarks/profile_runner.py` showed 104,271 calls to math.comb. Baseline results are in `benchmarks/baseline/`.
- Installed research dependencies in the local environment, including GOATOOLS 1.6.11. Used a separate Python 3.12 environment for documentation. The host also provides R 4.3.3.

## Phases 1–2 · Review and scope

Reviewed eight documented workflows against primary sources, recorded audit findings and dependencies in `docs/DEVELOPMENT_ROADMAP.md`. Primary target is the trace from an individual row back to inputs, counts and a reproducible statistical decision. Next task is the reader regression suite.

## C1 · Associations

Nine new regression cases failed against the original readers, including the end-to-end GPAD example with and without propagation. Added version-aware field selection, negative-row exclusion, source-specific evidence filters, optional ID qualification, gzip support and malformed-record accounting. Existing 1.x-style split records with the old `!gpa-version: 2.0` spelling are counted separately. The first full run passed 56 tests. Additional malformed layout checks followed. Next task is typed ontology closure and cache behavior.

## C2 · Ontology

Eight new graph tests initially failed. Built a typed graph for is_a and explicitly requested part_of, checked aliases and obsolete terms, and used topological order to compute closure or report a cycle. Cached names, edge types and IDs with content and policy keys, atomic replacement and recovery from malformed JSON. Cross-aspect edges are counted for diagnostics. The focused graph suite passed with 96% coverage of OBO and cache code. Ruff and all 66 tests passed. Preparation will apply the ID and diagnostic policy.

## C3 and M1 · Exact tests

Five statistical regressions failed on the old implementation. The suite now checks every feasible table through total 12 against direct combinatorial enumeration, asymmetric and extreme probabilities, fixed families and migration behavior. Ruff and all 71 tests passed. A diagnostic profile of the same problem under the new default took 0.819 profiled seconds, including synthetic fixture generation. The statistical contract changed, so this observation alone cannot support a speedup claim. Next run independent comparisons and wire the shared diagnostic workflow.

## Reference comparison

Ran `python benchmarks/validate_numeric.py` using base R 4.3.3, SciPy 1.15.3 and statsmodels 0.15.0. The first run flagged two exact one-in-twenty cases. Inspection verified the values analytically. A rerun retained both in `benchmarks/results/numeric.json` and tested for any additional disagreements. All 6,978 raw and 5,805 correction calculations fell inside the original numeric criteria.

## C4 and H1 · Shared validation and provenance

All 41 new preflight tests initially failed. A common input path now computes coverage and losses for actual member files before a run. The analysis CLI stages outputs, writes a schema 2 manifest only after successful computation and records effective options, file hashes, source revision and versions. Installed aliases now pass command-line arguments through. Updated the header-only ontology test to supply a valid term and changed the old disjoint-background expectation to a validation failure. Reinstalled the editable build as 0.2.0.dev0. The first full run passed 112 tests. Added extra checks for mixed IDs, write failures and ambiguous paths. Next implement semantic validation and result replay.

Full C4/H1 verification passed 118 tests with 89% overall coverage. Individual statistical and parsing modules exceeded 90%. Checked that installed gk_enrich passes arguments and that failed writers leave prior tables untouched.

## C5 · Semantic comparisons

Three tests exposed ancestor double expansion, direction-dependent tie handling and absent consistency checks. Defined the Jaccard comparison on closures and the remaining metrics on selected terms, with pooled maxima, separately sorted directional matches and no evidence from empty sets. The CLI can select over or under, and derives propagated frequencies separately for direct-only enrichment. Verified 225 singleton and multi-term scores against GOATOOLS or SciPy with independent NumPy reduction. Maximum absolute difference 4.44 × 10^-16. Next finish result replay.

## H2 · Result replay

A new `gokit explain` resolves schema 2 manifests, checks the selected table and all source digests, rebuilds the graph independently and recomputes the full selected family. It emits counts, expectation, fold enrichment and direct or inherited study evidence. JSON handles TSV, Parquet and JSONL runs. Standalone rows and output-only verification report limits explicitly. Report lookup now finds prefix manifests and displays coverage. Verified movement of a run tree, changes to an input, tampering with a different row and an absent input. All 130 tests passed with 91% overall coverage.

### Directional comparisons and display groups

The three-study test distinguishes shared, unique, opposite-direction and nonsignificant observations, checks the retained correction family and exercises three plot formats. The comparison table includes GO IDs and labels. A heatmap uses signs as well as color. Fixed missing subscript glyphs after inspecting the PDF rendered by pdftoppm. `python -m pytest --tb=short` passed all 135 tests. `ruff check src tests` passed.

### Source preparation

Verified SHA-256 values for GO.db, the three 3.22.0 organism packages and two files from the pasilla Git commit recorded in `benchmarks/sources.json`. The first-party ontology download was inaccessible from this environment, so all analyses use a matched, explicitly reconstructed GO.db subset. All four databases report the GO date 2025-07-22. The offline generator exported 39,906 nodes, 3,324 alternative IDs, 61,720 is_a edges and 6,598 part_of edges. The fly expression filter retained 8,148 genes. The plant and yeast populations contained 27,416 and 6,477 genes. Statistics for source coverage, missing IDs and evidence are in `benchmarks/results/public_inputs.json`. A probe run yielded 18,548 rows in two plant studies.

### Ontology profile on matched GO.db

The independent yeast comparison stopped on an ID absent from the active set. SQL verification found GO:0046177 in `go_obsolete`, mapping to YDR248C. Retain markers for 8,581 obsolete records for the diagnostic while excluding them from propagation and the Fisher family. The discovery exposed a parser bottleneck. At 7b05a1e cProfile attributed 41.289 of 54.378 instrumented seconds to 8,581 intersections of alias sets with a large dictionary. Directly probing the supplied aliases removed that inner scan. All graph fields matched the pre-change cached object. Two new alias-conflict order tests and ten existing graph/cache tests passed. Profiles are diagnostic, sensitive to overlap with other workloads, and excluded from comparative timing claims.

### Matched reference counts and term-level results

`python benchmarks/run_public.py` ran the CLI on five studies and two propagation policies and independently parsed the direct membership data. GOATOOLS and gokit obtained identical propagated sets under both policies. The raw ledger is `benchmarks/results/public.tsv.gz`. Confirmed exactly 47,713 primary and 48,370 sensitivity rows and zero count or threshold mismatches. Also found a headerless tabular layout where a wide row of GO IDs triggered GAF detection. A failing regression was fixed and 18 reader/integration tests passed.

### Statistical operating characteristics

Recorded 91,000 simulation outcomes (two modes per synthetic replicate, one per fly draw). On the first replicate of each synthetic design, the count shortcut exactly matched an explicit gene-by-term construction. Used the complete runner for the fly null. Computed the 12-gene distribution with integer masses. Assessed uncertainty between replicates. Full pilot and seven-block performance measurement are next.

### Full workflow profiling and verification

Pilot ran 20 conditions and all numeric checks. Profiling at b3ad2b3 on the 16,000-gene, 5,000-node branched graph identified 7,310 distinct exact probability calculations. The plant graph spent much of the profiled cold run in JSON cache encoding. Implemented a mode-directed integer sum of strictly more likely tables for the two-sided complement and a shorter exact inclusive or complementary sum for each one-sided test. Introduced a second, bounded denominator cache. Used single-pass JSON encoding, checksums and shared primary IDs on decode. A parseable cache corruption test failed before the change and passed afterward.

The suite passed 142 tests with 92% total coverage, 95% statistics, 100% enrichment and semantics, 93% associations and 96% OBO. All numeric ledgers, primary and sensitivity results for all organisms, and the four profiled result tables matched byte for byte after the changes. See `benchmarks/baseline/profile_workflow.json` and `benchmarks/results/profile_workflow.json`. These are instrumented diagnostics, excluded from timing comparisons.

### Traceability check

`python benchmarks/validate_replay.py` independently verified all five explanations against GOATOOLS. Of 240 study–term hits, 209 were direct and 31 inherited only. The script verified each relationship along the 41 nonempty witness paths. Replacing one unannotated fly gene with another eligible but unannotated ID yielded the identical 21,104-row numeric table. The original manifest correctly rejected the changed input. Source and table hashes are in `benchmarks/results/traceability.json`.

### Reporting and trace consistency

Explanations now verify alternative, family, namespace, ID policy, input format and ontology header consistency. The Markdown report reads any verified primary format, keeps top rows in bounded memory and explicitly protects the inputs and output files. Sixteen report and explanation tests passed. Added heatmap filter safeguards, numeric checks for plots, explicit network scores, visual scaling for unbounded Resnik values, effective layout settings and HTTPS downloads with staging against interruption. Fourteen figure, comparison and download tests passed.

### Seven-block measurement and tutorial

`python benchmarks/run_performance.py --out benchmark_results/measure` completed 140 measurements on b93c304. Verified seven different hash seeds and one result hash per condition independently of the harness. Copied the raw TSV and machine record to `benchmarks/results/`. Tested the complete offline tutorial and inspected the heatmap. Sphinx first flagged two section transitions and two short underlines. After correcting the source, `.venv-docs/bin/sphinx-build -E -W --keep-going docs /tmp/gokit-html` passed. Added a parser-generated command reference, Python API, equations, migration guide and coverage and background troubleshooting.

### Interpreter and package checks

Ran `python tools/test_interpreters.py .venv/bin/python .venv-test-*/bin/python` with isolated temporary directories and warnings raised as errors. All five Python versions passed all 155 tests. See `benchmarks/results/tests.tsv` for measured module coverage. Built both distributions, validated the citation file and distribution metadata, installed the wheel separately and ran the tutorial from the unpacked sdist. Added independent references, wheel and strict docs jobs to CI. Checks are local. No hosted CI or public release was triggered.

### Coverage sensitivity

Added the post hoc question to the protocol and ran `python benchmarks/coverage_sensitivity.py`. The denominators changed for both fly studies. An independent comparison of selected IDs in the two saved tables identified the sole lost term. No primary thresholds or rankings changed.

### Source checks

Reviewed the software and AI policies of the candidate journals and the GO attribution policy. Resolved the original publication date for Fisher, the issue date for the GO update, and the package-version and creator discrepancies in the Bioconductor records. `python paper/scripts/verify_references.py --registry --bib-only` matched all 35 citations, including 32 registered DOIs and 18 MEDLINE records.

### Independent exact reference

`python benchmarks/audit_exact.py` enumerated 396,248 support points in 3,328 distinct margin combinations using binomial coefficients from scratch. Every rounded two-sided probability and decision agreed in 117,187 rows over 12 families. The largest discrepancy from the rational BH envelope was 1.1102230246251565e-16 in absolute value. The standalone audit avoids the production recurrence, SciPy and GOATOOLS.

### Manuscript evidence and witnesses

Replayed all five selected terms and recorded every gene and source term with a typed path in `benchmarks/results/paths.tsv`. There were 251 sources across 240 counted hits. `python -W error paper/scripts/evidence.py` independently aggregated the paired results, signed label sets, trial summaries, Monte Carlo errors, Wilson intervals, timing distributions and replay counts. The 2,326 Fisher table instances include 2,324 distinct tables. Twelve R two-sided sums exceeded one by one binary64 step, preserved verbatim. The reference audit also checks the Seaborn paper because pypubfigs uses its theme function.

### Quantitative figures

Rendered vector PDF and SVG, 320 dpi PNG and 600 dpi RGB TIFF files using `python -W error paper/scripts/figures.py`. A plot bound check caught the fastest measured warm run of 0.13065 s. Expanded the axis and reran all checks. Inspected figures via `pdftoppm` and verified embedded fonts via `pdffonts`.

### First isolated rebuild and correction

Cloned 3635646 from local Git without hard links, installed the pinned dependencies in a fresh virtual environment and independently fetched all six source files. Every derived input checksum matched. Ran the draft reproduction driver in an empty scratch directory. Only the semantic reference ledger differed. The 225 gokit values matched, and the 30 differences were confined to GOATOOLS Wang scores, at most 3.33 × 10^-16. Repeated the comparison in three processes at seed 437 with identical output and at two different seeds with rounded reference differences. Added fixed-seed primary and sensitivity ledgers to exercise this behavior. Kept exact file comparisons for the clean rebuild.

### Research draft

Rendered a short article in Markdown, LaTeX, eight-page PDF and editable Word formats. The Word copy includes a native table, editable equations, continuous line numbers and page numbers. LibreOffice opened the document and rendered all pages. The PDF uses embedded fonts and captions next to the three figures. Checked 36 references, 230 derived quantities and 82 numerical insertions in the text. Added supporting methods, seven supplementary tables, figure sources and a single local reconstruction command.

### Study clustering review

Extended the comparative workflow with deterministic average linkage for nonempty bounded profiles and full-precision semantic tables. Wrote eight tests including explicit all-pair comparisons, permutation-invariant ties, exclusions and CLI round trips. Nineteen existing comparison and integration tests passed. `python benchmarks/validate_clusters.py` matched SciPy on 940 merges across 100 untied matrices. The maximum height difference was 2.22 × 10^-16. The offline example merged mixed and set B at zero dissimilarity, then set A at 0.8. Verified the tutorial, Ruff and fresh warning-strict Sphinx build.

### Mixed annotation namespaces

A review probe found that two databases reusing the same local identifier could pool annotations without a warning. Four new regression cases first failed, then passed after tracking stripped database prefixes on retained positive GAF and GPAD records. Preflight reports an affected population count and examples, strict mode rejects the ambiguity, and qualified IDs keep the sources distinct. Evidence-filtered and negated rows do not create an ambiguity. All 69 association and preflight tests passed with warnings treated as errors.

### Final interpreter and reporting checks

Ran `python tools/test_interpreters.py .venv/bin/python .venv-test-*/bin/python` on Linux. CPython 3.10.13, 3.11.16, 3.12.14, 3.13.15 and 3.14.7 each passed all 167 tests, none skipped, with warnings as errors. Overall line coverage was 94.68%. Individual critical modules ranged from 93.29% to 100%, now including clustering. Updated the recorded test matrix and CI checks for table regeneration, bibliography usage and script lint. Trimmed trailing empty lines in three archived baseline logs without changing measurements. Ruff and `git diff --check` passed.

### Article revision after review

Clarified the change of one input gene, the tail choice, the matched simulation draws and the study hierarchy. `python paper/scripts/reproduce.py --render-only --offline` checked 233 derived quantities, 84 insertions in the manuscript and 36 citations, and rendered the PDF, Word and all three figures. The 2,264-word count excludes headings, legends and references and includes the 185-word abstract. Checked page breaks and the absence of TeX layout warnings.

### Fixed-width arithmetic in the Python interface

A direct API probe with margins 110, 40, 23 and 14 exposed an overflow when exact weights were multiplied by fixed-width NumPy scalars. The CLI uses Python counts. Checked signed and unsigned inputs against independent combinatorial sums in all three tails. Fractional counts now fail even for trivial one-sided tails. A separate reduced-precision input probe crossed 0.05 after BH adjustment of 29 values in float16. The adjusted result from these same input values in binary64 is 0.0500030517578125. Enforced binary64 arithmetic for adjustment. Five new tests failed before the corrections. All 20 targeted inference and property tests then passed with warnings treated as errors.

### Reference checks after arithmetic changes

Ran the reference comparisons in optimized Python mode after replacing three removable assertions with exceptions. All 6,978 Fisher evaluations and 5,805 adjusted probabilities were numerically identical to their recorded gokit values. The only file changes were four cells in the correction ledger, where 0 and 1 are now serialized as 0.0 and 1.0. The semantic and hash-seed data also matched byte for byte. Defined the final timing analysis before inspecting the repeated trials. Preserve the initial series and two complete repeats, using final-code observations in the article.

### External annotation fixtures and revised matrix

After the scalar correction all 172 tests passed without skips or warnings under the five supported CPython versions. Overall line coverage was 94.68%, from 93.29% to 100% in the seven critical modules. The first clean reconstruction at 5e4edd3 matched all 19 original scientific records.

Used Ontobio excerpts for an independent GAF 2.2 and GPAD 1.2 reader comparison. GOATOOLS and gokit agreed on all 1,436 distinct pairs, including matching behavior under inclusion and exclusion of the specified evidence. GOATOOLS issued a nonstandard GAF header diagnostic and read all 105 data rows. Confirmed that each format in the GO Consortium's paired error files contributed zero isolated negative memberships and retained all three separately supported positives. Ran the four-file check online and offline. Added an explicit GPAD stream context to avoid an upstream file-handle warning. The integrated driver now verifies 20 generated files.

### Documentation review

Refined the meaning of a qualified GAF or GPAD identifier and the heatmap direction option. Recorded roadmap decisions for deferred term grouping, GO Slim, visualization and ranked inference. The Sphinx site built with `-E -W --keep-going` outside the tracked legacy site. `cffconvert --validate` passed the CFF 1.2.0 schema check.

### Clean builds, repeated timing and independent checks

The first fresh checkout at 5e4edd3 re-downloaded the biological sources, matched all 19 generated files, ran 140 timed processes and rebuilt the article with no tracked changes. The original and repeat trial designs and table hashes matched exactly. Wheel and source distribution passed Twine's strict checks. Fresh CPython 3.12.14 installations from each produced identical demonstration tables and JSON explanation. All six aliases worked. Replay recovered eight study hits with 1.6 expected, verified the primary table and seven inputs. Independently hashed all 18 outputs in the tutorial manifest.

The next fresh checkout, ab6b67f, installed the pinned dependencies and downloaded all ten sources. The raw comparison correctly stopped on six GOATOOLS values in the secondary seed sweep, changing two files. All primary data, calculations, gokit scores and simulation files matched. Verified the public data hashes before running the separate final timing command. Holding the seed at 0 and rebuilding the graph 100 times demonstrated two orders of summation for identical reference contributions. Rechecked all 20 files with a secondary-reference-only comparison and retained the differing records. Three independent harness tests pass, including rejection of changed primary values, altered gokit scores and inconsistent summaries. Base R reproduced all 19 simulation groups and four paired contrasts, then rejected a deliberately changed contrast in a temporary copy.

### Paired simulation audit

Matched outcomes by replicate within each global null and within the signal/minus-random-annotations pair. Recomputed all differences and Monte Carlo errors in base R. With 10% annotation probability, 126 of 5,000 pairs selected at least one term under the selected-tail rule alone. The reverse count was zero. The difference was 2.52 percentage points with paired Monte Carlo SE 0.22. Added the paired table and the R check to the reproduction command. Regenerated the article and checked page layout.

### Final timing and rendering

All 420 measured processes across the initial, review and final series completed. The final series ran from a clean ab6b67f checkout on the regenerated inputs with the final package code. The comparison engine verified workload hashes, randomized order, seeds, output hashes and statistics within each mode. All 60 groups of seven trials were recalculated from individual observations. Membership-returning fly medians were 1.36 and 3.40 s for gokit and GOATOOLS, respectively. For plant they were 1.96 and 3.54 s. Saved-cache medians were higher for three of six workloads on the final series. Three workloads changed ordering across series. The updated figure shows elapsed time and peak resident memory without extrapolating to other machines.

The final render checked 249 derived values, 91 numerical insertions, 36 reference entries, a main table and nine supporting table files. The PDF has eight pages, the abstract 185 words and the non-legend text including the abstract 2,330 words. Inspected the revised page layout, embedded fonts, figure bounds, 600 dpi LZW TIFFs and Word native equations.

### Publication export quality

Confirmed the package artifacts rebuilt byte for byte. The citation audit again matched 33 DOI and 18 MEDLINE records. LibreOffice displayed a second page number at left by counting the footer as a document line. Applied line numbering to the body alone and checked all 18 rendered review pages for a single page field. Added an independent export check for embedded PDF fonts, figure formats, exact PNG content inside Word, native mathematics, the editable table's cells against Table 1 and a body-only line count. The revised file passed. These changes affect export and verification only.

### Review tables

Added a linked and filterable workbook containing Table 1 and nine supporting tables. A second library opened the generated workbook and checked all 2,351 data cells against the sources. Verified frozen panes and links, rendered through LibreOffice, inspected the contents and a data sheet, and rebuilt byte for byte. The full-precision TSV files remain the basis for numerical verification. The reproduction command and CI generate and check the workbook.

### Three fresh reconstructions

From the source archive at 61c290f, installed the pinned environment with pip, fetched all ten external inputs and ran `python paper/scripts/reproduce.py`. The files matched the local copies, all 20 scientific records matched and the 46 files then in `paper/` matched their original checksums. In another fresh environment a clean clone at 590917b passed `python paper/scripts/reproduce.py --offline` with the previously documented six secondary reference changes and a clean Git working tree. A third environment used the source archive at 87cf8c9 with cached, verified inputs. This time all 20 scientific records matched exactly, including the auxiliary comparisons. All 49 files then in `paper/` matched, including the 29 regenerated files in the [output checklist](paper/results/rebuilt_files.sha256). The [reconstruction record](paper/results/REPRODUCTION.md) documents both outcomes and the four retained measurements.

### Offline documentation

Testing a trial delivery exposed a remote MathJax dependency in the methods page. Rendered equations as native MathML, converted the contingency table to an HTML table and verified builds with Sphinx 8.2.3 and 9.1.1. Added `python tools/check_site.py build/site` to CI and confirmed it rejected a missing file, a missing section and remote script and stylesheet references. All 529 local references in the HTML passed. A browser opened all 12 pages with network access disabled and displayed the 45 mathematical expressions. The methods page fit a 390-pixel viewport. Directly opening the default search page attempted to fetch snippets from other local files. Both offline builds disabled snippets. A search for enrichment returned 13 results, and the first opened the tutorial without a script error. The hosted site can keep its normal snippets.

### Local handoff and completion

The delivery rehearsal from 9fb4495 verified the 282 source-archive files against Git, excluding the older generated website under `docs/_build/`. Recovered the complete history from the local bundle, including 05ab697, and ran `git fsck --full --no-dangling` in the clone. Rechecked the individual exports, the 29 rebuilt artifact digests, all 12 figure files and their captions. Ran the installed Python 3.12 wheel on the extracted source tree in a path containing a space. The offline tutorial produced PDF, PNG and SVG plots. Replaying `GO:9900001` in `set_a` reproduced the JSON explanation byte for byte, including eight observed hits, 1.6 expected and seven adjusted hypotheses. The extracted manual passed both the local link check and the offline browser exercise.

Ruff checked formatting and lint across 95 files. The three reconstruction harness tests, base R simulation check, document export checks, reference metadata checks and `git diff --check` passed. The 16 [completion criteria](docs/COMPLETION.md) are met for this local research milestone. The subsequent status update changes only the progress records. The [review decisions](paper/VENUE.md) and [remaining limitations](KNOWN_ISSUES.md) apply before any release. No changes have been pushed, published or submitted.

## 2026-12-27 UTC · Release-specific technical note

Checked Git and PyPI. The published package was 0.1.7 and main was 05ab697. No v0.2 tag existed upstream or locally. Set the local package and citation to 0.2.0. No executable behavior changed apart from reporting the version. Specified the release comparisons and a fourth complete timing series before measurement.

The versioned source distribution and wheel were each built twice from clean inputs at `a1f0304`. The bytes were identical within each format. Both passed `twine check --strict` and the citation validated. Separate Python 3.12.14 installations ran the six console entry points and offline tutorial. All example tables and diagnostics matched across installations. On CPython 3.10.13 through 3.14.7 all 172 tests passed per interpreter, with no skips and 94.68% combined line and branch coverage per run.

In a fresh checkout the installed wheel regenerated all 20 scientific records. The two differences were isolated to the reported software version. See [the comparison](benchmarks/replication/v0.2.0/version_check.tsv). All three seed sweeps, public tables, integer audit, substitution records and simulated trials matched exactly. A separate release timing series is underway. The draft uses a single-author byline, the supplied author details and explicit flags for study-specific disclosures pending confirmation. No external action was taken.

The author confirmed that the same three professional roles, no-specific-grant declaration and no company participation apply to gokit. Updated both declarations and checked their presence in Word and PDF. The technical note is scoped to Preprints.org and names v0.2.0 and the supplied source distribution. Author review of the science and permission to make anything public are separate steps.

Completed all 140 v0.2.0 timing trials. The primary measurements now use this series. The original series at `ab6b67f` is retained under `benchmarks/replication/development`. All four series share the same designs and output hashes, covering 560 processes. The longest CLI trial took 24.04 s of wall time and 3.94 s of CPU time. Figure 3 includes the full range and no observations were excluded. The integrated preprint now includes three figures, one main table, a separate graphical abstract, seven pages of supplementary material and the workbook. All 2,651 workbook data cells matched the source tables.

## 2026-12-27 UTC · Preprint reconstruction

Installed the actual 0.2.0 source distribution in a clean CPython 3.10.13 environment beside a fresh export at `f74bd35` with no Git history. Ran `python paper/scripts/reproduce.py --offline` with the ten checksum-verified input files. All 34 [output digests](paper/results/rebuilt_files.sha256) matched, including the DOCX, PDF, LaTeX, supplementary material, graphical abstract, three figure sets, tables, workbook and two numerical ledgers. R verified 19 simulation summaries and four paired differences. All gokit values were identical. Six auxiliary GOATOOLS Wang scores at seed zero changed by at most 3.33 × 10⁻¹⁶. The observed difference table matched the earlier order experiment byte for byte. The [reconstruction report](paper/results/REPRODUCTION.md) keeps the release and development comparisons separate.

Built the 12-page Sphinx site with warnings as errors and verified links. Inspected the eight-page PDF, ten-page LibreOffice rendering and seven-page supplemental PDF. A separate extraction of the LaTeX package compiled to the same reader PDF. The supporting code packages the exact tagged tree with the distributions and checks the package, result and publication digests. Expanding the lint check to all three tool scripts found an unused import and long error messages in the old benchmark gate. Removed the import and wrapped the messages. Both success and failure cases gave byte-identical reports and exit codes. These edits are outside the package inputs.

The online citation refresh from a clean extraction matched 33 DOI records and 18 MEDLINE entries. Seven research-harness tests now cover the auxiliary rounding checks, changed source files, the module inventory, observations and the software transition report. Checked the tag-independent software and archive assembly using a clean export, including standalone compilation of the preprint's five-file LaTeX package.

## 2026-12-27 UTC · Local handoff

Extracted the candidate package at `43bd653` into a clean directory. All 299 companion checksums passed. Running the renderer against the source installation reproduced all 34 files. Rebuilding the installable package from this extraction yielded the exact recorded wheel and source bytes. Twine strict checks passed for both. The local handoff comprises the technical note, Word manuscript, graphical abstract, supplemental PDF, scientific archive, alternative LaTeX file set, workbook and software distributions. The tag records the tested package inputs and the study. There has been no public release, submission or external upload. Individual public actions still need explicit authorization.
