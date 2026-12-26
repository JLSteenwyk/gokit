# Decisions

- Preserve main and the user’s workspace files. Use a separate checkout and local commits. Keep the outstanding [optimization PR](https://github.com/JLSteenwyk/gokit/pull/1) separate, since it targets the legacy statistic and its timings involve other workloads.
- Test the shipped revision before scientific changes. Preserve the baseline probe as a characterization tool, separate from new regression assertions.
- Restrict initial inference to independently specified study sets, a supplied reference population and a hypothesis family determined before observing hits. Comparative summaries are descriptive.
