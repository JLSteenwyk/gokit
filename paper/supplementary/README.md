# Supporting information

The [article](../manuscript.md), [validation protocol](../../benchmarks/PROTOCOL.md) and [source record](../../benchmarks/DATA.md) define the analyses. The tables below are tab-delimited UTF-8 files. `NA` marks a quantity outside the scope of a particular design. [Reproduction instructions](../README.md) include the one-command build.

The [review workbook](../tables/gokit-tables.xlsx) combines the main table and each supporting table with filters. Table S5b reports the paired contrasts. For numerical work read the original TSV files, preserving literal text such as the `null` scenario. For pandas, specify `keep_default_na=False, na_values=["NA"]`.

## S1 Methods. Verification design

### Input transformation

The analysis reads the SQLite members of four archived packages after verifying the package hashes. The GO.db export carries primary and alternate identifiers and obsolete markers. It includes 61,720 within-aspect `is_a` edges and 6,598 `part_of` edges. The [inventory](../../benchmarks/results/public_inputs.json) records excluded relations, evidence frequencies before filtering, mapping counts, dates and derived hashes. The GO archive DOI identifies the source date. The export cannot reproduce every relation in an arbitrary GO release file. An obsolete yeast assignment from YDR248C to GO:0046177 contributes no count. A separate [annotation reader check](../../benchmarks/DATA.md#external-annotation-reader-checks) used excerpts from the Ontobio tests. GOATOOLS and gokit recovered the same 103 mouse and 1,333 fission yeast gene product–term pairs from 105 GAF and 1,984 GPAD records, respectively. GOATOOLS reported nonstandard GAF header metadata. All data rows were read. Three negated pairs in each of two GO Consortium test files contributed no memberships on their own. In the full test files each also had a positive record. Those memberships persisted. These examples test selected input fields. They cannot recover missing qualifiers in the public SQLite extracts.

The fly sample sheet and raw gene counts are pinned by repository commit and SHA-256. Library totals cover all rows before applying the expression criterion. For gene $g$ the ranking score is the mean of two treatment contrasts on $\log_2(1+10^6 c_{gi}/\sum_h c_{hi})$. The single-read group contains one treated and two untreated libraries, and the paired group contains two of each. Sort by score and break ties by FlyBase ID. No replacement of low-coverage members occurs in the post hoc sensitivity check. Treat the two extremes as dependent views of one study. There is no between-list significance test.

### Exact inference and comparison

The combinatorial weights are $w_k={K\choose k}{N-K\choose n-k}$ over $\max(0,n+K-N)\le k\le\min(n,K)$. Consecutive weights satisfy

$$
w_{k+1}=w_k\frac{(K-k)(n-k)}{(k+1)(N-K-n+k+1)}.
$$

The implementation transposes and swaps axes to reduce the support traversed, adjusting tail orientation. It caches at most 16,384 probability calculations and 128 denominators with at most 16,384 draws. The denominator is common to all terms in a study before canonicalization. The [standalone audit](../../benchmarks/audit_exact.py) forms each weight directly, groups exact ties, checks their total, ranks integer numerators and accumulates the BH minimum as rational numbers. It covered 3,328 distinct margins and 396,248 support points across 12 study families. All 117,187 rounded raw values and all rational decisions matched. The maximum absolute adjusted discrepancy was $1.11\times10^{-16}$.

The [R script](../../benchmarks/reference.R) and the Python harness compare inclusive one-sided and probability-ordered alternatives on every nonempty table up to total size 12, seven specified examples and 500 random tables. Two of the examples repeat small tables. R returned 1.0000000000000002 on 12 modal cases. These recorded values remain unmodified. For the lower tail of $((0,3),(3,0))$ and upper tail of $((3,0),(0,3))$, only one of 20 possible draws is as extreme. The R and SciPy results were 0.050000000000000024 and 0.05000000000000001, respectively. This explains both raw decision flags. All 5,805 adjustment outputs, including the identity option, met the tolerances. These results concern the sampled margins. Underflow can still occur for more extreme tables.

The [semantic reference](../../benchmarks/validate_semantic.py) constructs a seven-node synthetic ontology with two multiple-parent terms and one part–whole link. Nine singleton or mixed sets yield 45 unordered pairs including diagonals. Scores use SciPy Jaccard on independently expanded memberships, plus GOATOOLS Resnik, Lin and Wang term comparisons with separate NumPy best-match aggregation. Wang is tested under both edge policies. The corpus ensures equal denominators for information content. With unannotated members other tools may normalize differently. See [mathematical definitions](../../docs/methods.rst) for tie handling, edge weights and empty sets. The experimental reference file uses seed 437. In the recorded run, seeds 0 and 99 changed 23 and 30 external Wang values from the primary reference by at most $3.33\times10^{-16}$. Each of the 225 gokit scores remained identical. A repeat at the same seed can also change the order of floating-point additions in GOATOOLS. The [order experiment](../../benchmarks/replication/README.md) explains the six affected auxiliary reference values and the exact checks on the primary results.

The optional average-linkage study hierarchy uses bounded similarities. The [clustering comparison](../../benchmarks/results/linkage.tsv) used 100 untied matrices and checked all 940 merges against [SciPy](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.cluster.hierarchy.linkage.html). Child memberships and sizes agreed. The largest absolute height discrepancy was $2.22\times10^{-16}$. Ties use a deterministic study ID order. Empty sets are excluded. This is separate from grouping terms by identical population members.

GOATOOLS depends on SciPy and statsmodels. These are overlapping checks. R and exhaustive integer enumeration provide independent numerical evidence. The [tool comparison](../../docs/COMPETITIVE_ANALYSIS.md) covers eight workflows. Only GOATOOLS was matched for public enrichment and performance. Hosted mapping, database versions and different definitions of a score make unaligned service rankings unsuitable as numerical benchmarks.

## Supporting tables

### [S1 Table. Population, coverage and discoveries](../tables/S1_studies.tsv)

Each row is one study under one policy. `isa` uses only subclass edges. `part` adds part–whole edges. `annotated` restricts the fly population and existing lists to genes with at least one active annotation in any aspect, retaining subclass propagation. `n` in this file counts tests. `study_size` is the number of genes. The two annotation columns count members with a direct retained association. `selected_groups` counts representative IDs among discoveries, with membership equality required within aspects. No term was removed from inference. The [main table](../tables/Table1.tsv) uses the primary rows.

### [S2 Table. Sensitivity to inheritance](../tables/S2_edges.tsv)

Intersect signed pairs of term ID and direction separately within each study. `both` counts common pairs. `isa_only` counts losses after adding `part_of`. `part_only` counts gains when using both edge types. The 445 common signed findings, seven losses and 89 gains describe a change in analysis definition. Family size and p-values can change together.

### [S3 Table. Fly terms](../tables/S3_fly.tsv)

For each study, retain the target of the top replay, the shared positive term and the sole changed finding in the coverage diagnostic. These terms illustrate observed outcomes and were chosen after analyzing the data. `hits`, `n`, `K` and `N` are the four quantities in the article. `p` and `bh` are the original and BH-adjusted probabilities. The complete [primary and expanded observations](../../benchmarks/results/public.tsv.gz) and [coverage observations](../../benchmarks/results/coverage.tsv.gz) retain the unrounded reference columns.

### [S4 Table. Replayed evidence](../tables/S4_replay.tsv)

For each primary study, choose the minimum adjusted probability with ties broken by raw probability and GO ID. The [path table](../../benchmarks/results/paths.tsv) contains one witness for each contributing study–gene–source term tuple. A direct hit has a zero-step witness. Genes with both direct and inherited support count once under direct. The number of nonempty paths counts distinct source terms per replay. There can be several valid routes in a directed acyclic graph. [The integrity check](../../benchmarks/results/traceability.json) replaced FBgn0003501 with FBgn0000054 in a private copy. The identical table hash and differing input hashes test accidental substitution with an intact manifest. A party able to rewrite the manifest could also change the recorded hashes.

### [S5 Table. Simulated performance](../tables/S5_simulations.tsv)

Each synthetic design uses 5,000 independently sampled count matrices and evaluates two rules on each draw. The nine designs reuse random streams for paired perturbations. The additional 1,000 fly studies use the complete runner. The [raw table](../../benchmarks/results/simulation.tsv.gz) therefore has 91,000 study–rule observations. Within a replicate let $V$ and $T$ count null and signal rejections, respectively. `any` is the proportion with $V+T>0$, `fdr` is the mean of $V/\max(1,V+T)$ and `power` is mean sensitivity among planted signals. `raw_fpr` uses unadjusted probabilities and the number of null terms. Monte Carlo standard errors are the sample standard deviations of replicate statistics divided by the square root of the replicate count. `ci_low` and `ci_high` give Wilson 95% bounds for `any`. These intervals describe sampling across simulated studies.

The 50% random-loss design reduced sensitivity from 0.9541 (Monte Carlo SE 0.0013) to 0.5792 (SE 0.0036). The study-only loss and enlarged-background designs measure selection artifacts relative to the unperturbed biological model. They cannot estimate calibration under an exchangeable null after perturbation. All random streams, masks and sizes are fixed in [the simulation script](../../benchmarks/simulate.py).

### [S5b Table. Paired simulation contrasts](../tables/S5b_paired.tsv)

The exploratory paired analysis uses the same base draws for each pair of rules and for the full and randomly thinned signal data. Pair by replicate index and subtract the second condition from the first. For each null, the outcome is the indicator of at least one BH selection. At 10% annotation probability, 126 pairs had a discovery only under the selected-tail rule. None had a discovery only under probability ordering. In the sparse design no simulated pair differed. A zero sample standard error there describes the realized sample.

For planted signals, the outcome is the fraction of five detected. Random thinning reduced mean sensitivity by 37.488 percentage points with a paired Monte Carlo standard error of 0.354 percentage points. Fourteen replicates gained sensitivity after thinning. The standard error uses the sample standard deviation of paired differences divided by the square root of the number of pairs. These are simulation summaries. The [independent R calculation](../../benchmarks/check_simulation.R) reconstructs S5 and S5b from the raw trials.

### [S6 Table. Time, memory and repeated analyses](../tables/S6_performance.tsv)

Each condition has seven fresh child processes with different Python hash seeds. [Trial records](../../benchmarks/results/performance.tsv) contain randomized block and order, process load, timings and table hashes. The [machine record](../../benchmarks/results/performance.json) gives the CPU, Python environment, source commit, input digests and output comparison results. Quartiles use linear interpolation between ordered measurements, including both endpoints. `peak_mib` denotes the process high-water resident set size in MiB, including the interpreter, imports and preloaded data. `studies_per_s` divides each run's study count by wall time before summarization. API setup, first-study and subsequent study costs are reported where the worker recorded them.

The public API comparison starts after parsing, imports and graph construction. All tools calculate the same marginal tests. GOATOOLS constructs records with member sets and access to ontology objects. Both gokit membership and count-only modes are reported. Cold CLI time includes creating a cache. The saved-cache process checks and loads it. CLI times include table and manifest writing. Timing results are conditional on concurrent machine use. The profiled runs are excluded.

### [S7 Table. Workload parameters](../tables/S7_workloads.tsv)

Four synthetic configurations vary genes, ontology size, direct assignments, depth, parents, study size and reuse. The medium and batch configurations share the graph and population. The two public configurations reuse the verified is_a memberships. The historical workload uses the original post hoc tail in both programs and a separate table check. Its timing cannot be interpreted as a comparison of two-sided inference. [The harness](../../benchmarks/run_performance.py) describes the controlled setup and randomized order.

### [S8 Table. Repeated timing series](../tables/S8_replication.tsv)

The [replication protocol](../../benchmarks/PROTOCOL.md#review-stage-timing-replication) specified the final software revision for the paper before the review timing trials were inspected. The [initial](../../benchmarks/replication/initial/performance.tsv), [review](../../benchmarks/replication/review/performance.tsv) and [final](../../benchmarks/results/performance.tsv) trials ran at different times on the same machine. Each row reports a single series and condition. Workloads, seeds, execution order, thread settings, row counts and within-mode result hashes must match. The checks recalculate every recorded timing quartile. Load refers to the one-minute system load average at launch. Differences across revisions can reflect concurrent processes as well as software changes. Comparisons within a revision use the membership-returning variant of gokit when discussing GOATOOLS.

## Supporting data and credits

GO content is attributed to the Gene Ontology Consortium and its contributors under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The derived graph, filters, study selections and aggregate calculations change the original data. The [data inventory](../../benchmarks/sources.json) lists source-specific identifiers, release information and package licenses. Raw source archives are retrieved independently. OpenAI Codex assisted in writing the software, analyses, supporting text and figures. Verification scripts are linked throughout. Human investigators should evaluate these results and attributions before any submission.
