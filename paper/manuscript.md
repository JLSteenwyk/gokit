# gokit: A reproducible command-line toolkit for Gene Ontology enrichment analysis and comparative functional profiling

**Jacob L. Steenwyk**
Independent Researcher, Berkeley, California, USA
Correspondence <jlsteenwyk@gmail.com> \| ORCID [0000-0002-8436-595X](https://orcid.org/0000-0002-8436-595X)

## Abstract

An enrichment table can remain unchanged when the gene list that produced it changes. This makes it difficult to verify which genes contributed to a reported result. gokit v0.2.0 is a Python command-line toolkit for Gene Ontology enrichment and comparison of gene sets. It records each input file, reconstructs the family of tests behind a selected result and traces each contributing gene to its source annotations. A probability-ordered Fisher test replaces an earlier rule that chose a one-sided tail after observing the data. Across 5 lists from fly, plant and yeast, gokit and GOATOOLS agreed on counts and adjusted decisions for 96,083 study–term comparisons under two inheritance policies. In one fly list, 20 of 22 genes assigned to the term protein-containing complex inherited that assignment from descendant terms alone. Replacing one unannotated gene with another left all 21,104 rows in the two-list table identical. Replaying the analysis identified the altered file. These results illustrate how retaining the inputs and their checksums lets collaborators verify both the statistics and the genes behind an enrichment result.

**Keywords** Gene Ontology, enrichment analysis, functional annotation, Fisher’s exact test, reproducibility

## Introduction

Gene Ontology (GO) enrichment analysis asks whether a list contains more or fewer genes assigned to a term than expected. A gene can acquire that assignment directly or along several paths from more specific terms \[1, 2\]. Even when two analysts report the same term, their conclusions can depend on background eligibility, annotation propagation and inclusion of terms with zero hits. Incomplete reporting and unequal opportunities for gene selection complicate interpretation \[3, 4\].

GOATOOLS supports local analysis in Python, clusterProfiler compares lists in R and topGO uses graph structure during scoring \[5–7\]. g:Profiler, PANTHER, DAVID and Enrichr provide access to reference collections \[8–11\]. REVIGO summarizes long lists of terms \[12\].

A collaborator receiving one result from a batch analysis may want to recover the contributing genes, trace inherited assignments and recompute the adjusted probability. This study extends gokit’s local enrichment and semantic comparisons with a replay procedure for that task. It evaluates replay against independently computed memberships, conditional probabilities and a deliberate change to one input.

## Implementation and methods

### From files to a testable population

The `validate` and `enrich` commands share parsers for gene lists, a population, OBO graphs and GAF, GPAD, gene2go or ID-to-GO associations. Diagnostics report identifier normalization, duplicates, genes outside the population and annotation coverage. Evidence filters are optional. The parsers exclude negated records where the format carries negation, resolve unambiguous alternate GO identifiers and exclude obsolete terms. Missing parents and cycles halt graph construction.

By default, each gene receives the union of its direct terms and their `is_a` ancestors. Users can add `part_of` or suppress propagation. Multiple paths count once per gene and term (Fig 1). Studies reuse the graph and population counts. A manifest records SHA-256 checksums of inputs, including each listed study, and outputs, together with parameters, source labels and software versions. Given the original files and a trusted manifest, `gokit explain` verifies the inputs and primary result, reruns the study and reports the contributing genes, source terms and one path per source.

![Two source annotations contribute one hit in the higher-ranked list.](figures/Fig1.png)

**Fig 1. Tracing a term in the fly analysis.** (A) Two annotations for FBgn0010097 reach GO:0032991 and yield one hit. (B) Bars separate direct and exclusively inherited hits. Vertical marks show expected counts under uniform selection of 250 genes. (C) Fold enrichment for protein-containing complex (GO:0032991), extracellular space (GO:0005615) and cellular component organization or biogenesis (GO:0071840) uses a logarithmic axis. Blue and rose denote excess and deficit. The open circle exceeds the adjusted cutoff of 0.05. OpenAI Codex assisted with plotting code. Values were checked against the result and path tables.

### Conditional inference

Let $N$ be the eligible population size, $n$ the study size, $K$ the population count for a term and $x$ its study count. Unannotated genes remain in both denominators. Under uniform sampling without replacement, the expected count is $nK/N$ and fold enrichment is $Nx/(nK)$. The contingency table has rows $(x,n-x)$ and $(K-x,N-K-n+x)$. Fisher’s exact test \[13\] uses the conditional mass and default two-sided probability

$$
f(k)=\frac{\binom{K}{k}\binom{N-K}{n-k}}{\binom{N}{n}},
\qquad p=\sum_{k:\ f(k)\leq f(x)} f(k).
$$

The strictly more probable outcomes form a contiguous interval. Subtracting their integer weight from the denominator before division preserves ties and avoids floating-point cancellation. A recurrence, table symmetries and bounded caches reduce repeated work. Prespecified one-sided alternatives include the observed count.

Each study tests every term represented in the population and selected aspects, including zero study hits. The default pools all three aspects within a study. For $m$ ordered probabilities, the Benjamini–Hochberg (BH) adjustment is $q_{(i)}=\min(1,\min_{j\ge i}mp_{(j)}/j)$ \[14\]. Selection uses $q\leq0.05$ by default. Alternatives include Benjamini–Yekutieli, Holm, Bonferroni and unadjusted probabilities \[15, 16\].

### Comparing studies

An optional summary groups terms within an aspect that have identical population members. All tests remain available. The representative has the most ancestors, with ties broken by GO identifier. A comparison table and heatmap retain effect direction.

The Jaccard coefficient compares sets expanded with their ancestors \[17\]. Resnik and Lin use information content $\log(N/K)$ from propagated counts \[18, 19\]. Wang similarity uses the maximum product of edge weights along a path, with 0.8 for `is_a` and 0.6 for `part_of` \[20\]. These three methods average the best match for each original term in both directions, pooling the terms. Bounded measures support descriptive average-linkage clustering of nonempty studies using one minus similarity. The application compared overrepresented terms with $q\leq0.05$.

### Validation

Checks used R 4.3.3, SciPy 1.15.3, statsmodels 0.15.0 and NumPy 2.2.6 \[21–24\]. The grid covered every nonempty contingency table of total size up to 12, specified extremes and seeded random tables. Prespecified tolerances were $2\times10^{-12}$ absolute for reference values at least $10^{-4}$ and $10^{-8}$ relative below that boundary. Cutoff decisions were checked separately. A multiple-parent graph tested semantic comparisons against independently aggregated term scores.

Each synthetic design sampled 5,000 studies with independent annotation counts for 50 terms. The standard design selected 200 of 2,000 genes. Five signal terms, when present, had annotation probabilities of 0.22 inside the study and 0.10 elsewhere. Experiments varied list size, annotation loss and population eligibility. Outcomes included the proportion of studies with any discovery, its 95% Wilson interval \[25\], mean false discovery proportion and sensitivity. Paired contrasts used the same draws (Tables S5 and S5b).

### Public data

The analysis projected 39,906 active terms and two relationship types from GO.db 3.22.0, with GO source date 22 July 2025 \[26, 27\]. Fly, plant and yeast mappings came from matching Bioconductor packages after excluding evidence code ND \[28–30\]. The projection omits regulation edges. One obsolete yeast assignment was excluded. The association tables lack qualifiers, limiting verification of upstream negation handling.

The *Drosophila melanogaster* example used seven libraries from the *pasilla* knockdown study GSE18508 \[31, 32\]. Of 14,599 genes, 8,148 had at least 10 counts in three or more libraries. Ranking used treated minus untreated means of $\log_2(1+\mathrm{counts\ per\ million})$ within each read layout, weighting the two contrasts equally. The top and bottom 250 genes defined descriptive lists. This ranking does not test differential expression.

Controls comprised *Arabidopsis thaliana* chloroplast and mitochondrial loci by ATCG and ATMG prefixes \[33\] and *Saccharomyces cerevisiae* mitochondrial loci by chromosome. Each species had its own background. GOATOOLS 1.6.11 independently propagated associations over the same graph. Both programs used matched two-sided tests and BH families.

### Analysis and figure preparation

OpenAI Codex (GPT-6) helped design and implement the software, comparisons, simulations and verification scripts in response to instructions to improve gokit, test its statistical behavior and reproduce the results. Figures were drawn from saved observations with Matplotlib 3.10.9, seaborn 0.13.2 and pypubfigs 1.1.3, the Python implementation of ggpubfigs \[34–36\].

## Results

### Why the choice of tail matters

The earlier `both` option chose a one-sided tail after observing the direction. Suppose six of 12 genes carry a term. Drawing four genes and observing four hits gives an upper-tail probability of $1/33$. Zero hits is equally probable, so the two-sided probability is $2/33$. At a 0.05 cutoff, the earlier rule rejects 30 of 495 equally likely samples. The new rule rejects none for these margins (Fig 2A).

All 6,978 Fisher evaluations per reference (2,326 tables, 2,324 distinct) and 5,805 adjustment results met tolerance. Two one-sided cases had exact probability $1/20$. gokit stored 0.05, whereas R and SciPy rounded slightly above the inclusive threshold. All adjusted decisions agreed. Across 225 semantic comparisons the largest absolute discrepancy was $4.44\times 10^{-16}$. All gokit scores matched across 3 Python hash seeds. All 940 clustering merges on 100 untied matrices agreed with SciPy.

At 10% null annotation probability, 210 of 5,000 studies had a BH discovery (4.20%, 95% interval 3.68%–4.79%), compared with 6.72% under the earlier rule (Fig 2B). The paired difference was 2.52 percentage points (Monte Carlo standard error 0.22). Of 1,000 random fly lists, 6 yielded a discovery. Mean sensitivity for five signals fell from 95.4% to 57.9% after independent removal of half the annotations on average. Removing half only in the study or adding an ineligible background with lower coverage produced discoveries in every trial. Both changes violate exchangeability under the original biological null.

![Exact conditional probabilities and null discoveries.](figures/Fig2.png)

**Fig 2. Tail choice and null discoveries.** (A) Points show the unadjusted probability for each feasible hit count, offset horizontally for visibility. (B) Points show the percentage of studies with any BH discovery. Bars are 95% Wilson intervals from 5,000 trials per synthetic annotation probability or 1,000 random lists of 250 eligible fly genes under the new rule. Both rules used the same synthetic draws. Dashed lines mark 0.05 or 5%. OpenAI Codex assisted with plotting code. Independent enumeration and recalculation checked the plotted values.

### Agreement, inheritance and sensitivity

GOATOOLS and gokit agreed on counts and adjusted decisions for all 96,083 study–term rows across both graph policies. The largest absolute probability difference was $1.55\times 10^{-15}$. Of 47,713 primary rows, 42,478 had no study hits, including 25 significant deficits (Table 1). Adding `part_of` increased signed selections from 452 to 534, with 89 gained and 7 lost (Table S2). Plant and yeast mitochondrial lists shared 37 overrepresented labels. Selection by genome location makes these controls partly circular. Shared labels alone cannot establish evolutionary conservation.

**Table 1. Primary results using only `is_a` edges.**

| Study               |      N |   n |  Tests |  Zero | Over | Under | Groups |
|:--------------------|-------:|----:|-------:|------:|-----:|------:|-------:|
| Fly, higher         |  8,148 | 250 | 10,552 | 8,265 |   19 |    20 |     38 |
| Fly, lower          |  8,148 | 250 | 10,552 | 8,510 |    9 |    19 |     27 |
| Plant, chloroplast  | 27,416 |  88 |  9,274 | 8,860 |  172 |    16 |    174 |
| Plant, mitochondria | 27,416 | 122 |  9,274 | 9,022 |   83 |    35 |    116 |
| Yeast, mitochondria |  6,477 |  46 |  8,061 | 7,821 |   71 |     8 |     76 |

$N$ and $n$ are population and study sizes. Zero counts terms without study hits. Over and under count selected terms by direction. Groups count distinct selected population membership sets within aspects after correction.

Among 8,148 eligible fly genes, 667 lacked a FlyBase mapping to the annotation package. Extracellular space was the only overrepresented term shared by both lists. Ancestor expansion yielded 5 shared terms among 56 distinct terms (Jaccard 0.089). Both lists had fewer protein-containing complex annotations than expected (Fig 1B,C). In the higher list, 2 genes carried this annotation directly and 20 contributed only through descendants. The 2,120 population assignments implied 65.05 expected hits. The observed 22 yielded a fold enrichment of 0.338 and adjusted probability $4.57\times 10^{-8}$.

Restricting both lists and their background to annotated genes retained 201 higher-ranked genes, 199 lower-ranked genes and 6,758 eligible genes. Of 67 signed findings, 66 persisted in this post hoc analysis. The lower-list adjusted probability for GO:0071840 changed from 0.030 to 0.065. Direct enumeration with rational BH adjustment confirmed all 117,187 decisions including this analysis.

Replaying the smallest adjusted probability in each study recovered 240 hits, including 31 supported only by inheritance. An independent traversal verified every contributing gene and 41 nonempty source paths. Replacing FBgn0003501 with FBgn0000054 in the higher list exchanged two eligible genes without retained annotations. All 21,104 rows in the combined table remained byte-identical. Replay identified the altered file (Table S4).

### Computational cost

Seven randomized blocks of fresh processes measured wall time and peak resident memory on a shared Linux workstation with an AMD Ryzen Threadripper PRO 7995WX (Fig 3). Numerical libraries used one thread (Tables S6 and S7). For the two fly lists, median command-line times were 3.83 seconds with a fresh ontology cache and 2.85 seconds with a saved cache. Reuse increased median time in 1 of 6 workloads. The longest command-line run took 24.04 seconds of wall time and 3.94 seconds of CPU time.

With identical pre-expanded memberships, Python analyses returning gene members took a median 1.07 seconds for gokit (interquartile range 1.03–1.23) and 3.56 for GOATOOLS (3.48–5.00) on fly. Plant medians were 2.69 and 4.38 seconds. Median peak resident memory on fly was 116 and 297 MiB, respectively. Timings include population setup and result construction and exclude imports and graph parsing.

Across 4 revisions (560 measured processes), output hashes matched within each workload and mode. The gokit median was lower in 8 of 8 membership comparisons. Cache timing order changed in 4 workloads (Table S8). Differences in returned objects and machine load limit comparisons.

![Measured wall time and peak resident memory by workload, cache and API.](figures/Fig3.png)

**Fig 3. Wall time and peak resident set size (RSS) for gokit v0.2.0.** (A) Timing starts before command-line import and ends after table and manifest output. Fresh and saved refer to the ontology cache. The operating-system cache was uncontrolled. (B) API timings exclude input loading. GOATOOLS returns members. gokit was timed with and without them. RSS includes imports and loaded data. Open points show 7 runs per condition, filled symbols the median and lines the interquartile range. The first time axis is logarithmic. OpenAI Codex assisted with plotting code. Quantiles and bounds were checked against individual measurements.

## Discussion and conclusion

The gene substitution shows why retaining a results table alone is insufficient. A collaborator with the original files and manifest can recover the genes, inspect their paths and reconstruct an adjusted probability without storing every membership list in every output row. Checksums cannot establish whether the background was appropriate.

Selective annotation loss can create systematic differences even when the original labels were exchangeable. Restricting eligibility to annotated genes changes the population of interest and cannot generally repair selection bias. Dependence among overlapping terms limits extrapolation from the observed null frequencies. BH guarantees require assumptions on dependence \[15\].

gokit is intended for explicitly defined, unranked gene sets. Large supports make exact integer arithmetic costly, very small probabilities can underflow on conversion to floating point and termwise comparisons can grow quadratically. Independent evaluations across annotation releases and models of unequal gene detectability would help assess generalizability.

## Code and data availability

The analyses use the MIT-licensed [gokit](https://github.com/JLSteenwyk/gokit) release **v0.2.0**. The supplement includes the exact source archive `gokit-0.2.0.tar.gz` (SHA-256 prefix `a06e0fef78f27ede`), scripts, tables, source identifiers and checksums. Install with `python -m pip install gokit-0.2.0.tar.gz`. All 172 tests passed on Linux with Python 3.10–3.14. The Gene Ontology Consortium and contributing databases provide GO content under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Graph projection and filtering are described above.

## Author contributions

Jacob L. Steenwyk developed gokit, defined the goals of this evaluation and directed software development and manuscript preparation.

## Funding

This research did not receive any specific grant from funding agencies in the public, commercial, or not-for-profit sectors.

## Competing interests

Jacob L. Steenwyk is an employee of Serova Bio, Inc., Founder and CEO of SPARKIT Science Inc., and advisor to ForensisGroup Inc. These companies did not participate in the design of the study, collection or analysis of data, preparation of the manuscript, or decision to publish. Steenwyk developed the software evaluated here.

## Acknowledgments

OpenAI Codex (GPT-6) assisted with literature checks, code, analyses, graphical abstract, figures, supporting materials and manuscript drafting. Independent implementations, integer enumeration and recalculation from recorded observations checked the numerical results. The author is responsible for the interpretation and final text.

## References

1. Ashburner M, Ball CA, Blake JA, Botstein D, Butler H, Cherry JM, et al. Gene Ontology: tool for the unification of biology. Nat Genet. 2000;25(1):25–29. doi:[10.1038/75556](https://doi.org/10.1038/75556)

2. The Gene Ontology Consortium. The Gene Ontology knowledgebase in 2026. Nucleic Acids Res. 2026;54(D1):D1779–D1792. doi:[10.1093/nar/gkaf1292](https://doi.org/10.1093/nar/gkaf1292)

3. Wijesooriya K, Jadaan SA, Perera KL, Kaur T, Ziemann M. Urgent need for consistent standards in functional enrichment analysis. PLoS Comput Biol. 2022;18(3):e1009935. doi:[10.1371/journal.pcbi.1009935](https://doi.org/10.1371/journal.pcbi.1009935)

4. Young MD, Wakefield MJ, Smyth GK, Oshlack A. Gene ontology analysis for RNA-seq: accounting for selection bias. Genome Biol. 2010;11(2):R14. doi:[10.1186/gb-2010-11-2-r14](https://doi.org/10.1186/gb-2010-11-2-r14)

5. Klopfenstein DV, Zhang L, Pedersen BS, Ramírez F, Warwick Vesztrocy A, Naldi A, et al. GOATOOLS: A Python library for Gene Ontology analyses. Sci Rep. 2018;8(1):10872. doi:[10.1038/s41598-018-28948-z](https://doi.org/10.1038/s41598-018-28948-z)

6. Wu T, Hu E, Xu S, Chen M, Guo P, Dai Z, et al. clusterProfiler 4.0: A universal enrichment tool for interpreting omics data. Innovation (Camb). 2021;2(3):100141. doi:[10.1016/j.xinn.2021.100141](https://doi.org/10.1016/j.xinn.2021.100141)

7. Alexa A, Rahnenführer J, Lengauer T. Improved scoring of functional groups from gene expression data by decorrelating GO graph structure. Bioinformatics. 2006;22(13):1600–1607. doi:[10.1093/bioinformatics/btl140](https://doi.org/10.1093/bioinformatics/btl140)

8. Kolberg L, Raudvere U, Kuzmin I, Adler P, Vilo J, Peterson H. g:Profiler—interoperable web service for functional enrichment analysis and gene identifier mapping (2023 update). Nucleic Acids Res. 2023;51(W1):W207–W212. doi:[10.1093/nar/gkad347](https://doi.org/10.1093/nar/gkad347)

9. Mi H, Muruganujan A, Huang X, Ebert D, Mills C, Guo X, et al. Protocol Update for large-scale genome and gene function analysis with the PANTHER classification system (v.14.0). Nat Protoc. 2019;14(3):703–721. doi:[10.1038/s41596-019-0128-8](https://doi.org/10.1038/s41596-019-0128-8)

10. Sherman BT, Panzade G, Dotrang T, Hao M, Xu L, Li X, et al. DAVID: a web server for functional annotation and functional enrichment analysis of gene lists (2025 update). Nucleic Acids Res. 2026;54(W1):W367–W373. doi:[10.1093/nar/gkag470](https://doi.org/10.1093/nar/gkag470)

11. Kuleshov MV, Jones MR, Rouillard AD, Fernandez NF, Duan Q, Wang Z, et al. Enrichr: a comprehensive gene set enrichment analysis web server 2016 update. Nucleic Acids Res. 2016;44(W1):W90–W97. doi:[10.1093/nar/gkw377](https://doi.org/10.1093/nar/gkw377)

12. Supek F, Bošnjak M, Škunca N, Šmuc T. REVIGO Summarizes and Visualizes Long Lists of Gene Ontology Terms. PLoS One. 2011;6(7):e21800. doi:[10.1371/journal.pone.0021800](https://doi.org/10.1371/journal.pone.0021800)

13. Fisher RA. On the interpretation of χ² from contingency tables, and the calculation of P. J R Stat Soc. 1922;85(1):87–94. doi:[10.1111/j.2397-2335.1922.tb00768.x](https://doi.org/10.1111/j.2397-2335.1922.tb00768.x)

14. Benjamini Y, Hochberg Y. Controlling the False Discovery Rate: A Practical and Powerful Approach to Multiple Testing. J R Stat Soc Series B Stat Methodol. 1995;57(1):289–300. doi:[10.1111/j.2517-6161.1995.tb02031.x](https://doi.org/10.1111/j.2517-6161.1995.tb02031.x)

15. Benjamini Y, Yekutieli D. The control of the false discovery rate in multiple testing under dependency. Ann Stat. 2001;29(4):1165–1188. doi:[10.1214/aos/1013699998](https://doi.org/10.1214/aos/1013699998)

16. Holm S. A Simple Sequentially Rejective Multiple Test Procedure. Scand J Stat. 1979;6(2):65–70. <https://www.jstor.org/stable/4615733>

17. Jaccard P. The distribution of the flora in the alpine zone. New Phytol. 1912;11(2):37–50. doi:[10.1111/j.1469-8137.1912.tb05611.x](https://doi.org/10.1111/j.1469-8137.1912.tb05611.x)

18. Resnik P. Using Information Content to Evaluate Semantic Similarity in a Taxonomy. Proceedings of the Fourteenth International Joint Conference on Artificial Intelligence. 1995. pp. 448–452. doi:[10.48550/arXiv.cmp-lg/9511007](https://doi.org/10.48550/arXiv.cmp-lg/9511007)

19. Lin D. An Information-Theoretic Definition of Similarity. Proceedings of the Fifteenth International Conference on Machine Learning. 1998. pp. 296–304. <https://mlanthology.org/icml/1998/lin1998icml-information/>

20. Wang JZ, Du Z, Payattakool R, Yu PS, Chen C-F. A new method to measure the semantic similarity of GO terms. Bioinformatics. 2007;23(10):1274–1281. doi:[10.1093/bioinformatics/btm087](https://doi.org/10.1093/bioinformatics/btm087)

21. R Core Team. R: A Language and Environment for Statistical Computing. Vienna, Austria: R Foundation for Statistical Computing. 2024. <https://www.R-project.org/>

22. Virtanen P, Gommers R, Oliphant TE, Haberland M, Reddy T, Cournapeau D, et al. SciPy 1.0: fundamental algorithms for scientific computing in Python. Nat Methods. 2020;17(3):261–272. doi:[10.1038/s41592-019-0686-2](https://doi.org/10.1038/s41592-019-0686-2)

23. Seabold S, Perktold J. Statsmodels: Econometric and Statistical Modeling with Python. Proceedings of the 9th Python in Science Conference. 2010. pp. 92–96. doi:[10.25080/Majora-92bf1922-011](https://doi.org/10.25080/Majora-92bf1922-011)

24. Harris CR, Millman KJ, Walt SJ van der, Gommers R, Virtanen P, Cournapeau D, et al. Array programming with NumPy. Nature. 2020;585(7825):357–362. doi:[10.1038/s41586-020-2649-2](https://doi.org/10.1038/s41586-020-2649-2)

25. Wilson EB. Probable Inference, the Law of Succession, and Statistical Inference. J Am Stat Assoc. 1927;22(158):209–212. doi:[10.1080/01621459.1927.10502953](https://doi.org/10.1080/01621459.1927.10502953)

26. Carbon S, Mungall C. Gene Ontology Data Archive (release 2025-07-22). Zenodo. 2025. doi:[10.5281/zenodo.16423886](https://doi.org/10.5281/zenodo.16423886)

27. Carlson M. GO.db: A set of annotation maps describing the entire Gene Ontology (version 3.22.0). Bioconductor. 2025. doi:[10.18129/B9.bioc.GO.db](https://doi.org/10.18129/B9.bioc.GO.db)

28. Carlson M. org.Dm.eg.db: Genome wide annotation for Fly (version 3.22.0). Bioconductor. 2025. doi:[10.18129/B9.bioc.org.Dm.eg.db](https://doi.org/10.18129/B9.bioc.org.Dm.eg.db)

29. Carlson M. org.At.tair.db: Genome wide annotation for Arabidopsis (version 3.22.0). Bioconductor. 2025. doi:[10.18129/B9.bioc.org.At.tair.db](https://doi.org/10.18129/B9.bioc.org.At.tair.db)

30. Carlson M. org.Sc.sgd.db: Genome wide annotation for Yeast (version 3.22.0). Bioconductor. 2025. doi:[10.18129/B9.bioc.org.Sc.sgd.db](https://doi.org/10.18129/B9.bioc.org.Sc.sgd.db)

31. Brooks AN, Yang L, Duff MO, Hansen KD, Park JW, Dudoit S, et al. Conservation of an RNA regulatory map between Drosophila and mammals. Genome Res. 2011;21(2):193–202. doi:[10.1101/gr.108662.110](https://doi.org/10.1101/gr.108662.110)

32. Huber W, Reyes A. pasilla: Data package with per-exon and per-gene read counts of RNA-seq samples of Pasilla knock-down by Brooks et al., Genome Research 2011 (version 1.41.0). Bioconductor. 2026. doi:[10.18129/B9.bioc.pasilla](https://doi.org/10.18129/B9.bioc.pasilla)

33. Berardini TZ, Reiser L, Li D, Mezheritsky Y, Muller R, Strait E, et al. The Arabidopsis information resource: Making and mining the “gold standard” annotated reference plant genome. Genesis. 2015;53(8):474–485. doi:[10.1002/dvg.22877](https://doi.org/10.1002/dvg.22877)

34. Hunter JD. Matplotlib: A 2D Graphics Environment. Comput Sci Eng. 2007;9(3):90–95. doi:[10.1109/MCSE.2007.55](https://doi.org/10.1109/MCSE.2007.55)

35. Waskom ML. seaborn: statistical data visualization. J Open Source Softw. 2021;6(60):3021. doi:[10.21105/joss.03021](https://doi.org/10.21105/joss.03021)

36. Steenwyk JL, Rokas A. ggpubfigs: Colorblind-Friendly Color Palettes and ggplot2 Graphic System Extensions for Publication-Quality Scientific Figures. Microbiol Resour Announc. 2021;10(44):e00871–21. doi:[10.1128/MRA.00871-21](https://doi.org/10.1128/MRA.00871-21)
