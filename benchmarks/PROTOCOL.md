# Validation protocol

Set before inspecting the comparison results. Preserve mismatches in raw output and investigate disagreements before interpreting biological results.

## Conditional probabilities

Use the study-versus-remainder table in the order (study hits, study misses, remainder hits, remainder misses). Compare all feasible tables through total 12, selected symmetric and asymmetric extremes, and a seeded sample with larger margins. Include zero cells and degenerate margins. Test each of greater, less and probability-ordered two-sided alternatives in SciPy and R. Independently enumerate integer weights in the small-table tests.

Require absolute error at most 2 × 10^-12 for probabilities at least 10^-4 and relative error at most 10^-8 below this value. Check exact zero separately, never treating a small nonzero reference as zero. Values below binary64 range require an explicit underflow note. Flag all disagreements at 0.05 regardless of tolerance. Probability near-ties can be treated differently by R's tolerance. Diagnose rather than silently adjusting thresholds.

## Corrections and reference software

Compare unrounded probabilities after identical term selection. Verify BH, BY, Holm, Bonferroni and no adjustment against R and statsmodels (identity for none) on tied, boundary, tiny and seeded random vectors. Use the same numeric rule, require exact agreement in counts and record every classification disagreement. For GOATOOLS pre-expand the same memberships, then compare to native propagation separately. Use identical explicit population, study and correction families. Report tool versions, every unmatched term and any incompatible definitions.

## Performance and operating characteristics

Keep raw replicates. Measure isolated processes, set one numerical thread, report wall-clock time and peak resident memory. Separate cold ontology cache, persisted ontology cache and in-process reuse. Verify scientific outputs match before comparing timing. Compare like-for-like statistics across tools and flag setup differences. Do not infer speed from profiled code alone. Report uncertainty over independently sampled studies for null and planted conditions, and distinguish per-hypothesis false positives, per-study false discovery proportions and true-positive sensitivity. Use a fixed seed and test threshold 0.05.

### Observed boundary cases

The first strict run flagged two decisions for investigation. For the two complementary one-sided tables with margins (3,3) in a population of six at maximum separation, the exact numerator is one and the denominator is 20. In both cases the stored R and SciPy values are slightly above 0.05. The comparison keeps these flags, proves the boundary independently, and fails for new unexplained cases. No tolerance was relaxed. This check applies to raw p-values only.

## Public applications

Define the following contrasts before examining enrichment results. Use GO.db and the organism packages at 3.22.0. Require equal GO source dates. Export active BP, MF and CC nodes and same-aspect is_a and part_of relationships. Use direct package associations excluding ND (no biological data). Primary results use is_a propagation, probability-ordered two-sided tests, BH within study over all three aspects and cutoff 0.05. Repeat with part_of added as a sensitivity check. Keep the original population denominators including unannotated members.

- Fly. Use all pasilla genes with at least 10 counts in at least 3 of the 7 libraries. For each gene calculate log2(1 + counts per million) using library totals over all count rows. Contrast treated versus untreated means within each read layout, then average the two differences with equal weight. Order by effect then FlyBase ID. Use the 250 genes at each extreme. These are descriptive rankings, without tests of differential expression. Map by FlyBase ID, pooling positive memberships for repeated mappings and reporting collisions.
- Plant. Use all distinct gene IDs in org.At.tair.db. Select ATCG and ATMG loci separately as chloroplast and mitochondrial gene sets.
- Yeast. Use distinct nonempty systematic names with a gene record and chromosome assignment in org.Sc.sgd.db. Select mitochondrial chromosome 17. Check the assignment using the chromosome-length table and a known mitochondrial locus.
- For the two mitochondrial sets, intersect GO IDs selected as overrepresented within each species using its own population. This is a comparison of labels. No inference on orthology or evolutionary conservation is intended.

Run GOATOOLS on the identical propagated memberships and compare every count, raw and adjusted p-value, selected ID and sign by study. Independently derive the native is_a memberships from the exported graph with GOATOOLS. Save all rows and source hashes, record underflows and keep differences visible. Replay a selected result through the public CLI.

## Simulation design

Plan fixed before running the simulations. Set generator seed 172935 and cutoff 0.05. Use 5,000 independent replicates per synthetic scenario. Each replicate has 2,000 genes, 200 in the study unless specified, and 50 independent annotation columns. A null column labels every gene with probability p. Independently draw counts in the study and the remainder from their binomial distributions. This samples the sufficient statistics of the full binary matrix exactly. Remove any column absent from the whole population. Run the actual Fisher and BH functions. Evaluate the old choice of a post hoc tail on the same draws as the current two-sided procedure.

- Global null p values of 0.02, 0.10 and 0.35 cover sparse to dense annotations.
- Five signal columns have probability 0.22 in the study and 0.10 elsewhere. The remaining 45 columns have probability 0.10 throughout. Also vary study size to 100 and 400.
- Thin annotations by independent random removal with probability 0.50 in the signal design. Compare with the full data. To study bias, remove 50% from the study only under the global null. In a separate global-null setting, extend the otherwise eligible background by 2,000 ineligible genes with annotation probability 0.02. The latter two measure spurious discoveries relative to the original biological null. The observed contingency tables no longer have exchangeable labels.
- Sample 1,000 separate studies of 250 genes uniformly without replacement from the eligible fly population. Keep its actual ontology and annotation overlap fixed. Run the full enrichment engine under the default two-sided rule. Independence here applies to sampling across replicates, not to terms within a study.

Save per-study raw rejection counts, false discoveries, true positives and tested denominators. Estimate marginal raw false-positive rate, mean false discovery proportion (zero for no discoveries), probability of any discovery, and mean sensitivity. Report Monte Carlo standard errors of replicate means and Wilson 95% intervals for binary events. Separately enumerate all possible outcomes for the illustrative 12-gene table at 0.05. Make no claim of universal FDR control under arbitrary GO dependence.

## Performance design

Use seven measured replications per condition in fresh Python processes, with one numerical-library thread and a different hash seed per replicate. Randomize condition order within blocks. Record raw elapsed and CPU seconds and process high-water RSS. Describe medians and interquartile ranges. This shared machine has other jobs. No machine-specific CI cutoff or universal runtime claim. Use isolated scratch directories and compare entire result tables. Interpret unsigned numeric differences with the same predeclared probability rule. Only summary timings are stochastic.

1. Time gokit from immediately before importing its CLI through producing the manifest and TSV tables, excluding interpreter launch. Change the cache location for each cold run. Independently prepare an ontology cache for warm runs. The operating system page cache is uncontrolled. Use synthetic DAGs of increasing size, density, depth and parent number, vary study count on the same graph and include the real fly and plant workflows. Include setup, parsing, inference and output.
2. On the exact public fly and plant memberships validated against GOATOOLS, time the Python APIs. Supply the same pre-expanded mappings. Exclude input parsing, DAG construction and dependency imports. Include population setup, correction and result object creation. Time both gokit counts alone and gokit with memberships, since GOATOOLS includes members. Report the components separately. Compare counts, BH decisions and numbers again in the performance harness.
3. On the original seeded 3,000-gene workload, compare the upstream selected-tail code at 05ab697 against the compatibility rule with matched output. Keep this separate from all two-sided comparisons. Verify the original revision when loading it. Profile a full public run including semantics separately from all timing runs.

## Follow-up test of traceability

After examining the original study results, extend the single replay example to the most significant term in each primary study (minimum BH, then raw p and identifier). This is a verification exercise on known results. Use an independent GOATOOLS graph walk to check population and study members, direct annotations, every step of every path, and the distinction between direct and inherited-only hits. Demonstrate a limitation of result tables with an input substitution test. Change one unannotated eligible fly gene to a different eligible unannotated gene in a private copy. Verify both that the recomputed primary numerical table stays byte-identical and that replay from the original manifest detects the input change. A manifest must be trusted independently. This demonstration tests detection of accidental changes.

## Post hoc coverage sensitivity

The trace audit revealed many unannotated fly IDs. As a post hoc diagnostic, restrict the original eligible population and each already selected study to genes with at least one retained direct association in any aspect. Do not re-rank or fill in the removed positions. Use the primary is_a policy and the original all-aspect BH procedure. Compare study and population coverage, the intersection and differences of signed discoveries, and both rows for GO:0032991 and GO:0005615. Verify that term counts and tested IDs stay fixed, that only the denominators change in the input tables and that GOATOOLS agrees on the new analysis. Conditioning on annotation changes the scientific question. No claim that conditioning corrects selection bias is intended.

## Independent integer audit after collecting the tables

As an additional correctness check, enumerate every feasible overlap for each distinct combination of N, n and K across both public policies and the coverage diagnostic. Form each mass independently with binomial coefficients. Group exact ties and check the total against the common denominator. Sort the full unrounded integer numerators by study, calculate the BH envelope as rational numbers and compare every raw probability, adjusted probability and decision to the saved rows. Require identical correctly rounded raw probabilities and decisions, and absolute BH differences within the original tolerances. This bypasses both the optimized recurrence and external statistical libraries.

## Reference summation order

During a clean reconstruction, the 225 gokit scores and all study results matched bit for bit. The reference column differed in 30 Wang cases by at most 3.33 × 10^-16. The GOATOOLS 1.6.11 implementation sums contributions from an unordered intersection. Now run semantic comparisons under Python hash seeds 437, 0 and 99, retaining seed 437 as the primary ledger. Require exact stability of gokit scores, record the corresponding reference variations, and enforce the original numerical tolerance in every process. The first unseeded ledger remains in the local history at commit 3635646. No probabilities or raw observations were rounded to force agreement.

## Study clustering check

For the optional average-linkage output added in review, compare merge membership, group size and dissimilarity against [SciPy linkage](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.cluster.hierarchy.linkage.html) on 20 continuous random symmetric matrices at each of 2, 3, 5, 12 and 30 studies (generator seed 7757). Require identical unordered child indices and sizes and a height discrepancy at most 10^-14. Check ties against the stated lexical rule independently because implementations can order them differently. Test empty profile exclusion, profile selection and reconstruction from the stored matrix separately. This check concerns descriptive study clustering and has no effect on any individual term test.

## Review-stage timing replication

The first timing series at `b93c304` predates the optional study hierarchy, the mixed-database diagnostic and a scalar conversion in the Python API. Repeat the seven blocks and all 20 conditions in a clean checkout at `5e4edd3` and again with the final arithmetic conversion. Use the last series for the article because it covers the final inference code, regardless of relative performance. Preserve the two earlier series in full. Require identical workload definitions, hashes of numerical results within each mode, term counts, seeds and randomized order across series. Check the same measurements in all series. Record any technical discrepancy before comparing times.

Report medians separately. Do not pool observations across revisions or infer causal effects of code changes from shifts on this shared machine. In particular, check whether the order of the two membership-returning APIs and the direction of each saved-cache comparison persist. These repeats are sensitivity checks on one host.

### Annotation reader follow-up

This exploratory check arose during review because the public SQLite files omit qualifiers. Compare all recorded memberships and a fixed evidence inclusion/exclusion pair in two [external excerpts](DATA.md#external-annotation-reader-checks). In a separate GO Consortium challenge file for each of GAF and GPAD, isolate explicit negations from overlapping positive rows. Record the headers, row counts, filtering outcomes and membership digests. Preserve reference header diagnostics. Keep these inputs separate from the five biological analyses.

## Review amendments to verification

Follow-up on the second fresh checkout showed that hash seed 0 by itself does not fix the order of GOATOOLS sums. The [reconstruction audit](replication/README.md) preserves all six auxiliary differences. Keep the primary comparisons and every gokit column exact. Check secondary Wang scores against the 2 × 10⁻¹² agreement requirement and enforce the additional 2 × 10⁻¹⁵ reference-drift bound. Confirm that all reported summaries, error fields and hashes are regenerated from each run's observations. Leave the recorded column unmodified. These safeguards were developed after observing the discrepancy.

For the repeated synthetic outcomes, calculate exploratory within-replicate differences between rules for each of the three global nulls and between full and randomly thinned signal designs. Use the replicated difference itself to estimate the Monte Carlo standard error. Check all reported simulation outcomes and paired contrasts in base R. These quantify simulation precision, with no inference about the effect size in any organism.

## Release verification for v0.2.0

The preprint identifies a specific software distribution. Repeat the public analyses, external comparisons, simulations and reconstruction with gokit 0.2.0. Compare every scientific record with the development run. Identify differences in software labels separately from numerical changes. Repeat the five-interpreter tests and check the distributions after installation.

Collect one new complete timing series on the versioned package with the same 20 conditions, seven randomized blocks, input hashes and order as before. Use this series for Fig 3 and S6 regardless of the direction of the comparison. Retain the three development series separately in S8. Require the same workload and result digests, changing only the expected gokit version among the version fields. Do not pool measurements across revisions or interpret fluctuations as effects of the version label.
