# Functional enrichment software and the design of gokit

## Question and scope

This is a targeted methods review, checked 26 December 2026 against the linked articles and manuals. It covers eight tools selected for local analysis, hosted enrichment or interpretation of GO terms. It does not estimate tool popularity or establish a performance ranking. The design question is which evidence a collaborator needs to reconstruct a single result in a multi-study analysis.

### What is the sampling frame?

The [Gene Ontology Consortium](https://doi.org/10.1093/nar/gkaf1292) curates a changing vocabulary and functional annotations. Its [enrichment guide](https://geneontology.org/docs/go-enrichment-analysis/) recommends a reference set representing the genes eligible for selection. The choice matters even if the count of annotated study genes stays constant. Population-wide frequencies, the observed overlap and the number of hypotheses can change independently. Preserve the explicit reference list, report losses and distinguish an unannotated member from an unmeasured gene.

[GOATOOLS](https://doi.org/10.1038/s41598-018-28948-z) provides local Python analysis and GO grouping. Its evaluation included simulated data and an expression study. It supplies a useful independent implementation for comparisons with matched term sets. [clusterProfiler 4.0](https://doi.org/10.1016/j.xinn.2021.100141) connects overrepresentation, ranked-list enrichment, custom annotations and multi-list comparisons to R workflows. A ranked analysis targets a different question from testing a selected subset. The comparison here should use binary membership and document the universe.

### Where does graph structure enter?

[Alexa et al.](https://doi.org/10.1093/bioinformatics/btl140) use GO topology during scoring to account for dependence between related groups. The [topGO manual](https://bioconductor.org/packages/release/bioc/vignettes/topGO/inst/doc/topGO_manual.html) distinguishes classic from topology-aware algorithms. Carrying a child annotation to a parent changes the parent count. Removing genes explained by child terms during testing changes the hypothesis. Grouping significant terms after testing changes presentation. These operations must be reported separately.

[REVIGO](https://doi.org/10.1371/journal.pone.0021800) groups similar terms to reduce long result lists and supports multiple visual summaries. Shared ancestors alone do not establish identical evidence. A compact summary should retain a trace from each representative to every original row. [Wang et al.](https://doi.org/10.1093/bioinformatics/btm087) use information in the graph itself for semantic comparisons. In contrast, information-content methods depend on the reference corpus. Report the relation types, corpus and aggregation rule with the resulting matrix.

### Which decisions do hosted services make?

[g:Profiler](https://doi.org/10.1093/nar/gkad347) integrates identifier conversion with enrichment, ordered queries and user-defined backgrounds. Its default g:SCS correction differs from BH. [PANTHER](https://doi.org/10.1038/s41596-019-0128-8) offers reference-based overrepresentation as well as enrichment of scored lists. Its [evolutionary framework](https://doi.org/10.1002/pro.4218) connects gene families with functional information. A different annotation snapshot or inferred identifier mapping may change the table before a statistical test runs.

[DAVID](https://doi.org/10.1093/nar/gkag470) integrates annotation and enrichment. Its [functional annotation guide](https://davidbioinformatics.nih.gov/helps/functional_annotation.html) documents a conservative EASE score derived by decrementing the observed hits and clustering using shared gene membership. [Enrichr](https://doi.org/10.1186/1471-2105-14-128) describes significance, rank deviations and a combined ranking score. The [2016 update](https://doi.org/10.1093/nar/gkw377) expands the gene-set library ecosystem. Rankings and adjusted probabilities answer different questions. Do not test software agreement by comparing the first ten rows of default reports.

## Implications for development

Make the primary unit of validation a term and a study, indexed by the exact background, mapping policy and ontology. First check memberships, then table margins, then raw probabilities and finally the whole family of corrected values. Use the [GAF](https://geneontology.org/docs/go-annotation-file-gaf-format-2.2/) and [GPAD](https://geneontology.org/docs/gene-product-association-data-gpad-format/) specifications to select positive annotations. Restrict propagation to relations the [GO relation guide](https://geneontology.org/docs/ontology-relations/) supports for grouping. Retain complete numeric results alongside descriptive cross-study summaries. The proposed contribution is an integrated local workflow for tracing these decisions, with reproducible measurements of agreement and cost.
