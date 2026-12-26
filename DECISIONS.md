# Decisions

- Preserve main and the user’s workspace files. Use a separate checkout and local commits. Keep the outstanding [optimization PR](https://github.com/JLSteenwyk/gokit/pull/1) separate, since it targets the legacy statistic and its timings involve other workloads.
- Test the shipped revision before scientific changes. Preserve the baseline probe as a characterization tool, separate from new regression assertions.
- Restrict initial inference to independently specified study sets, a supplied reference population and a hypothesis family determined before observing hits. Comparative summaries are descriptive.

- Follow the [GO grouping guide](https://geneontology.org/docs/ontology-relations/). Use is_a by default and accept part_of as an explicit addition or separate policy. Reject unsupported relationships. Do not infer an obsolete replacement from a suggestion. Expose cross-namespace edges as a diagnostic since older fixtures deliberately mix aspects.

- `both` and `two-sided` mean probability-ordered Fisher inference. `legacy` reproduces the selected-tail rule and `legacy-over` the prior hit-only family. Standard alternatives label effect direction from integer cross products, including `equal`. Use the whole selected population-supported family, including zero-study hits, once per study.
- Canonicalize row and column margins to minimize the support and sum integer hypergeometric weights with exact tie inclusion. Round once at the final division. A bounded lookup stores only final probabilities. See `benchmarks/PROTOCOL.md` for validation criteria.
