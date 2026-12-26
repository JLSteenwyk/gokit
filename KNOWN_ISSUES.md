# Limits of the development version

The [starting audit](docs/REPOSITORY_AUDIT.md) is historical. The current [migration guide](docs/migration.rst) explains changes to inference, identifier handling, propagation, precision and output. The following limits remain.

## Interpretation

- Define the eligible population before selecting the study. Diagnostics cannot establish exchangeability. Unmeasured genes, annotation bias and identifier mismatch can change the conclusions. The [sensitivity analysis](benchmarks/results/coverage.json) changes both the study and population denominators.
- The default BH family pools eligible terms within a single study. It does not control selection across studies, alternative edge sets or exploratory subsets. Nested and overlapping terms induce dependence. Compare labels and clusters descriptively. No inference on differences, gene regulation or evolutionary conservation is implemented.
- Tests condition on integer margins. Probabilities are returned as binary64. The CLI warns about underflow. Two [boundary cases](benchmarks/results/numeric.json) equal 1/20 mathematically and are just above the cutoff in two reference engines. Compare unrounded values. Legacy TSV is intentionally rounded for comparisons.
- Population membership groups can hide meaningful distinctions between terms. The original tests and mapping remain available. A similarity hierarchy is sensitive to the choice of term set and metric. Empty studies are excluded from clustering.

## Source data

- The official GO distribution endpoints returned HTTP 403 during this work. The [data record](benchmarks/DATA.md) documents a dated export from GO.db and matching organism databases. The projection omits relationships outside the selected same-aspect graph. The organism databases lack annotation qualifiers. Separate [reader challenges](benchmarks/results/readers.json) exercise negative records. They cannot audit upstream curation.
- GAF, GPAD and gene2go parsing checks the fields needed for enrichment. It does not perform all GO quality checks, normalize species, resolve orthology or convert gene products to genes. Check the taxon, feature level and database prefix. Strict mode is advisable for new inputs. Prefix removal can merge IDs. Use qualified IDs consistently where needed.
- The fly lists rank a descriptive contrast across seven libraries. They have no differential expression model. Genome location partly determines the organelle examples, limiting their value as independent functional validation. Mapping losses and coverage differ among sources.
- Raw archives are external and can move. Save verified local copies when permitted. A checksum failure requires investigating the source revision. Never substitute newer data under an existing digest.

## Operation

- Replay needs a trusted manifest and access to all original input paths or an intact relative layout. It verifies one primary output and the selected study's family. Each supporting direct annotation receives a single deterministic path. A digest alone cannot establish authenticity or recover a missing file.
- Reusing an output prefix can leave optional files from a prior run. Use a new directory or consult the latest manifest. Graph caching can increase elapsed time on small workloads. Large tables, dense graphs, full memberships and unrestricted semantic comparisons can require substantial time or memory. Timings describe one shared Linux host.
- Local tests cover CPython 3.10–3.14 on Linux. Windows, macOS, other interpreters and hosted CI remain unverified. Exact reference-file comparisons use pinned versions and can fail on different libraries. Rendering may differ with other fonts. The default rebuild retains actual timing, profile and interpreter records.
- The source ZIP has no Git history. The optional historical benchmark needs the Git checkout or bundle. The installable source distribution contains the tutorial. The research checkout contains the data analysis, validation records, documentation sources and paper.

## Release and publication

No upstream change, package release, public archive or submission is authorized. [Journal suitability and disclosure](paper/VENUE.md) require human assessment. Investigators must verify interpretation, authorship, affiliations, competing interests, funding, contributions and maintenance plans. External replication and a user study would strengthen the utility claim. See the [roadmap](docs/DEVELOPMENT_ROADMAP.md) for further evaluations.
