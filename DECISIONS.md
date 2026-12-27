# Decisions

- Preserve main and the user’s workspace files. Use a separate checkout and local commits. Keep the outstanding [optimization PR](https://github.com/JLSteenwyk/gokit/pull/1) separate, since it targets the legacy statistic and its timings involve other workloads.
- Test the shipped revision before scientific changes. Preserve the baseline probe as a characterization tool, separate from new regression assertions.
- Restrict initial inference to independently specified study sets, a supplied reference population and a hypothesis family determined before observing hits. Comparative summaries are descriptive.

- Follow the [GO grouping guide](https://geneontology.org/docs/ontology-relations/). Use is_a by default and accept part_of as an explicit addition or separate policy. Reject unsupported relationships. Do not infer an obsolete replacement from a suggestion. Expose cross-namespace edges as a diagnostic since older fixtures deliberately mix aspects.

- `both` and `two-sided` mean probability-ordered Fisher inference. `legacy` reproduces the selected-tail rule and `legacy-over` the prior hit-only family. Standard alternatives label effect direction from integer cross products, including `equal`. Use the whole selected population-supported family, including zero-study hits, once per study.
- Canonicalize row and column margins to minimize the support and sum integer hypergeometric weights with exact tie inclusion. Round once at the final division. A bounded lookup stores only final probabilities. See `benchmarks/PROTOCOL.md` for validation criteria.

- The original research milestone used the local identifier 0.2.0.dev0. The standalone preprint uses v0.2.0. Hatch reads the version directly from `src/gokit/__init__.py`. Manifests store paths relative to their directory and separate normalized settings from the original argument vector. Dry runs use the same input preparation but skip inference.
- Count unannotated background genes in denominators. Allow completely unannotated studies as potential depletion examples with a warning if the population has usable annotations. Reject empty overlap with the population or unusable background mappings. String-to-integer autodetection must improve overlap without dropping or merging population or association keys.

- Replay verifies the declared primary table and original inputs, then checks every statistic in the selected study's family. Hashes detect changes relative to a trusted manifest. They do not authenticate an untrusted run. Each original assigned term contributing to the selected GO row has one deterministic shortest witness path. Alternate paths are not enumerated.
- For semantic sets, ancestor expansion changes Jaccard membership only. Lin and Resnik use propagated population frequencies, including when ORA is direct-only. Wang uses maximum path products (is_a 0.8 and part_of 0.6). Aggregate term scores by the pooled mean of all row and column maxima. An empty set contributes no similarity evidence.

- Use exact equality of the tested population member sets within each aspect for optional display grouping. All corresponding study memberships and directions then coincide. Choose the term with most ancestors, breaking ties by GO ID. Preserve every original row in the correction and in a separate mapping. Broader similarity clustering remains exploratory.
- A comparison's scope counts selections of either sign. Show signs separately, distinguish untested from unselected and report no test of differences between studies.

- Integer two-sided summation can subtract the strictly more probable central interval by unimodality of hypergeometric weights. The subtraction precedes division, preventing loss of small tail probabilities to cancellation. Use the shorter tail for prespecified one-sided tests. Cache up to 16,384 returned probabilities and 128 denominators for canonical support widths at most 16,384.
- Cache schema 3 protects a compact, non-executable JSON payload with a leading 32-byte SHA-256 digest. It detects accidental corruption and is disposable. A checksum attached to its own data does not authenticate origin. Full explanations rebuild from the identified sources.

### Study clustering

Add opt-in average linkage for bounded similarities. Exclude empty profiles from the tree, identify them explicitly in the output and preserve lexical tie ordering. Omit Resnik because 1 minus a score above one is negative. Keep the unsummarized similarity table at round-trip precision. This supports reproducible exploration across studies. Semantic clustering of GO terms with a cut threshold remains distinct and out of the publication scope.

### Ambiguous local names

Keep the existing local-ID default for GAF and GPAD 1.x for compatibility. Report collisions within the eligible population after evidence and negation filters. Recommend matching qualified IDs in the population and study, or a curated crosswalk. Strict mode rejects any such ambiguity. The simple mapping-only reader emits a Python warning when its input would pool different source databases.

### Integer inputs and adjustment precision

Use the integer index protocol at the public Fisher boundary. This converts fixed-width scalars before subtraction, caching and combinatorial arithmetic while rejecting fractional counts. Convert probability scalars to binary64 before adjustment products. This does not recover information lost to rounding before analysis. The ordinary command-line data already use these representations.

### Reviewing reproducibility

Preserve all unrounded external results. At a fixed Python hash seed, GOATOOLS can sum a shared set in two orders. Confirmed with repeated construction at seed 0. Require exact equality of the primary file, all gokit results and all non-Wang values. Separately verify reference rounding in the auxiliary seeds, with a record of every changed value and an independent reconstruction of summary fields and digests. Avoid assuming the number of changed cells is fixed. Rerun comparison on exact, changed and deliberately corrupted data. Check paired simulation differences using a separate R calculation.

## Preprint milestone

- Prepare a standalone technical note for Preprints.org. Use the exact local version 0.2.0. The public 0.1.7 package implements different inference and has no full replay. Identify the distribution by tag, source filename and SHA-256. Include it with the reproduction materials so the paper has no dependency on a separate repository deposit or software DOI.
- The earlier research package at e7d088d remains a historical record. Preserve its measurements. Repeat the verification and timing protocol on the package being described. External distribution and posting require explicit authorization.
