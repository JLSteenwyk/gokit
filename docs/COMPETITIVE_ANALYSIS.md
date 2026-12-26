# Comparing workflows

The table describes documented capabilities and prerequisites. It is a guide to study design, not a benchmark of services. See the [source review](LITERATURE_REVIEW.md) for primary evidence. A network connection may be needed to install a local package or fetch data.

| Tool | Execution and interoperability | Statistical or interpretive focus | Comparison constraint |
|---|---|---|---|
| [GOATOOLS](https://doi.org/10.1038/s41598-018-28948-z) | Local Python and scripts, caller-supplied graph and annotations | Fisher tests, correction options, GO grouping | Align term eligibility, evidence and propagation before measuring numeric agreement. |
| [clusterProfiler](https://doi.org/10.1016/j.xinn.2021.100141) | R and Bioconductor, annotation packages or custom mappings, plotting ecosystem | Overrepresentation, ranked enrichment and multi-list exploration | Audit effective universe and gene-set size filters. Ranked enrichment requires scores. |
| [topGO](https://bioconductor.org/packages/release/bioc/html/topGO.html) | R and Bioconductor, GO graph and gene selection inputs | Classic and graph-aware tests, including elim and weight | A topology-adjusted score need not match the marginal test. |
| [g:Profiler](https://doi.org/10.1093/nar/gkad347) | Hosted API and interactive tool, clients in multiple languages | Hypergeometric enrichment, g:SCS by default, ID translation | Record service version, domain and correction. Network and remote ID mapping enter the workflow. |
| [PANTHER](https://doi.org/10.1038/s41596-019-0128-8) | Web analysis, curated classification and reference lists | Fisher overrepresentation and scored-list analysis | Decide which category set, species and reference list apply. |
| [DAVID](https://davidbioinformatics.nih.gov/helps/functional_annotation.html) | Hosted annotation, gene conversion and reports | Modified Fisher EASE score, term clusters by membership | Single-hit terms have a different treatment. Clustering can change display. |
| [Enrichr](https://doi.org/10.1093/nar/gkw377) | Web, library-based analysis and programmatic access | Fisher and additional ranking scores | Archive library identity and compare the same statistic. |
| [REVIGO](https://doi.org/10.1371/journal.pone.0021800) | Hosted downstream analysis of GO ID and score lists | Semantic redundancy reduction and visual summaries | Requires upstream term results. Changes in representatives are separate from changes in p-values. |
| gokit, proposed milestone | Python CLI, local OBO and association files, batch list, structured outputs | Auditable marginal tests, per-study families and evidence reconstruction | User must specify a defensible population and compatible IDs. Scope excludes ranked tests and automatic orthology inference. |

### Decision

Prioritize GOATOOLS for executable comparisons, SciPy and R for reference probabilities, and statsmodels and R for corrections. These permit a common local input with no server-side translation. Compare semantic term scores separately because graph, frequency denominator and aggregation policy can differ. Focus the paper on the ability to reconstruct an enrichment result and measure where agreement breaks. Avoid a feature-count competition.
