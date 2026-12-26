# Development roadmap

## Publication milestone

Given original inputs and a saved batch result, a colleague should be able to identify the genes counted for a term, inspect any inherited evidence and verify the four table cells, raw probability and adjustment family. The same workflow must run for a single study. A paper can describe the resulting software and measured agreement without assuming a performance advantage.

The baseline [audit](REPOSITORY_AUDIT.md), [literature review](LITERATURE_REVIEW.md) and [comparison](COMPETITIVE_ANALYSIS.md) motivate these choices. Each work item ends with a test or artifact. “Depends on” refers to earlier IDs.

| ID and priority | Problem and implementation | Benefit and cost | Acceptance evidence and dependencies |
|---|---|---|---|
| C1 Critical | Negative and misplaced annotations change counts. Read versioned records, filter negation and optional evidence codes, keep distinct gene–term pairs. | Correct memberships. Parsing adds checks and diagnostics. | Exact reader and CLI sets with true GAF, GPAD 1.x/2.0, gene2go and id2gos records, including malformed and mixed records. |
| C2 Critical | Inactive relationship options and stale ontology IDs change propagation. Resolve alternative IDs, exclude obsolete terms, parse typed edges, detect cycles and version the cache. | Biological control over inherited counts at the cost of a larger graph. | Diamond and cycle fixtures, multiple edge policies, cache changes on data or policy edits. Depends on C1 for integration. |
| C3 Critical | Observations determine the default tail and over-only term universe. Use probability ordering for two-sided tests and all eligible population terms before adjustment. | Calibrated tests with explicit legacy behavior. Requires migration for changed results. | Exact enumeration, SciPy and R comparisons, BH/BY/Holm/Bonferroni verification, old golden fixtures in compatibility mode. |
| C4 Critical | Incompatible IDs and empty studies can produce misleading output. Share parsing and diagnostics across validation, dry runs and execution. | Defensible denominators with up-front parsing cost. | Missing, malformed, disjoint, mixed and duplicate inputs diagnosed consistently. No study silently vanishes. Depends on C1–C3. |
| C5 Critical | Semantic calculations depend on ordering and unpropagated counts. Define comparison sets, relationship weights, information denominator and empty behavior. | Interpretable scores with possible differences from earlier reports. | Hand-worked terms, reference calculations, symmetry and tie reproducibility. Depends on C2 and C4. |
| H1 High | Incomplete manifests cannot identify changed study members. Bind results to effective options, inputs and implementation. | Reliable replay in exchange for hashing and metadata. | Editing a member changes its digest. Installed and manifest versions agree. Preserve reading old metadata. Depends on C4. |
| H2 High | The explanation command has no statistical trace. Read a selected row, verify run provenance, recover direct and inherited genes, and check the adjustment. | Row-level audit in text and JSON. Replaying original files can take time. | Exact counts, alternatives and adjusted values for single and batch runs. Missing input, changed file and ambiguous selection checks. Depends on H1. |
| H3 High | Independent evidence is missing. Match GOATOOLS counts and tests, simulate known null and enriched groups, analyze public data. | Quantifies agreement and limitations. Adds optional validation dependencies. | Raw measurements, versioned sources, uncertainty, analysis scripts and an end-to-end regeneration command. Depends on C1–C5. |
| M1 Medium | Repeated sums dominate the profile. Reuse margin computations and population counts. | Lower CPU cost bounded by cache memory. | Repeatable matched runs, independent numerical checks and resource measurements. Depends on C3. |
| M2 Medium | Batch tables hide shared and unique signals. Add a directional matrix and an accessible comparison graphic with original row identifiers. | Quick comparison at the cost of an extra table and optional rendering. | Recover shared and unique terms and verify signs and threshold behavior against the raw studies. Depends on C3–C5. |
| M3 Medium | Long lists are hard to read. Evaluate traceable representative terms and a nonredundant summary. | Condensed display can hide heterogeneity. Retain all tests. | If implemented, map every collapsed term back to a representative, stratify by direction and namespace, report retained counts. Depends on M2. |
| F1 Future | GO Slim projections and semantic clusters require reference subsets and thresholds. | Can aid navigation, but choice of subset or distance can change conclusions. | Evaluate retention and stability across ontologies before adding an inference-facing option. Depends on C5. |
| F2 Future | Ranked tests, automatic cross-species mapping, GUI and distributed processing address other use cases. | Broader access at the cost of new assumptions, validation and maintenance. | Revisit only with independent use cases, matched comparators and dedicated tests after the publication milestone. |

### Gates

1. Commit red-to-green regression work in small local changes. Preserve full-precision numeric evidence. Document changes that affect earlier analyses.
2. Compare identical statistical contracts. Predeclare tolerances before examining benchmark differences. Require exact counts, no unexplained significance changes and report both relative and absolute probability errors. Measure elapsed time and process memory in independent runs.
3. Rebuild from clean sources, check documentation, run the supported Python matrix, render and inspect figures, verify manuscript citations and reproduce quantitative outputs. Complete a four-perspective review before declaring the milestone ready for maintainer evaluation. Keep all release and submission actions separate.

### Milestone outcomes

| Scope | Outcome and evidence |
|---|---|
| C1–C2 | Implemented and tested. See [reader challenges](../benchmarks/results/readers.json), [graph tests](../tests/test_graph_policy.py) and the [public propagation comparison](../benchmarks/results/public.json). |
| C3–C5 | Implemented. [Reference calculations](../benchmarks/results/numeric.json), [exact audit](../benchmarks/results/exact.json), [preflight](../tests/test_preflight.py) and [semantic checks](../benchmarks/results/semantic_seeds.json) cover the revised behavior. Two raw cutoff discrepancies are explained in the protocol. |
| H1–H2 | Implemented. The [offline example](tutorial.rst) covers replay for a single family in a batch. [Public source paths](../benchmarks/results/paths.tsv) and a [substitution experiment](../benchmarks/results/traceability.json) test the evidence. |
| H3 and M1 | Implemented. See the [validation design](../benchmarks/PROTOCOL.md), [workload definitions](../paper/tables/S7_workloads.tsv) and [timing table](../paper/tables/S6_performance.tsv). |
| M2–M3 | Implemented. Separate directional matrices, a heatmap, exact within-aspect membership groups and optional average linkage for **studies**. Identical population sets imply equal counts and effect directions within each study. All rows remain available. The [methods](methods.rst) distinguish the cluster tree from the representative-term display. |
| F1–F2 | Deferred. Broader semantic clustering of **terms** and GO Slim mappings change the interpretation of retained categories. Ranked inference, automatic ortholog mapping, a GUI and distributed execution expand the statistical or deployment scope. |

### Next evaluations

For term reduction, compare each proposed representative to the unfiltered table. Report the fraction of selected terms and unique contributing genes retained, within-group effect-direction conflicts and changes under ontology updates. Evaluate GO Slim using a dated organism-specific subset and explicitly report unmatched and multiply assigned terms. Information-content filters should be evaluated against annotation coverage and shown as an optional display after correction. A general similarity threshold can collapse terms with different member genes.

The signed heatmap, grouped counts, term bars and semantic network answer the current comparison questions. Dot plots and set intersections would be useful for many-study reports if users can recover the underlying memberships. The paper illustrates ontology paths for one gene. A general path viewer would need tests of crowded graphs and explicit selection of which paths to show. For performance work, measure large families and batches before choosing more parallelism or a different storage format.
