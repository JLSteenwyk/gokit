# gokit

Test a list of genes for Gene Ontology (GO) enrichment or depletion, compare several lists against one background, and trace a result back to its genes and ontology edges.

**gokit v0.2.0.** Install the matching source archive or checkout to use these examples. Confirm that `gokit --version` prints `gokit 0.2.0`. The published 0.1 series used a different default test. Read the [migration guide](docs/MIGRATION.md) before comparing analyses across versions.

[Walkthrough](docs/tutorial.rst) · [Command reference](docs/advanced/index.rst) · [Methods](docs/methods.rst) · [Python API](docs/api.rst) · [FAQ](docs/frequently_asked_questions/index.rst) · [Issues](https://github.com/JLSteenwyk/gokit/issues)

## Run the example

From this source tree with Python 3.10 or newer, create an environment and install the package. On Windows use `.venv\Scripts\activate` instead of the POSIX activation command.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install .
gokit --version
bash examples/mini/run.sh
```

The offline example uses 40 fictional genes, seven terms and three studies. It writes coverage, tables, replay evidence and figures to `benchmark_results/tutorial/`. [Walk through each step](docs/tutorial.rst) to see why the two genes without annotations stay in the denominator. Install `'.[io]'` to enable Parquet, or `'.[dev,io]'` in editable mode for development.

![Three example studies with transport enriched in all three and disassembly depleted only in set A.](docs/_static/img/figures/tutorial_heatmap.png)

## Analyze your own data

Use a population containing **all genes eligible to enter your study**. For example, use genes that met a prespecified expression filter before ranking. Unmeasured genes, obsolete annotations and incompatible identifiers can change the interpretation of a result.

```bash
gokit validate --study hits.txt --population eligible.txt \
  --assoc annotations.gaf.gz --obo go-basic.obo --json
gokit enrich --study hits.txt --population eligible.txt \
  --assoc annotations.gaf.gz --obo go-basic.obo --out results/contrast
gokit report --run results/contrast
```

Inspect coverage before interpreting p-values. Input files can be local and versioned. `gokit download --out-dir data` fetches the **current** GO basic and generic slim OBO files, which can change. Record the source DOI and annotation version with `--go-doi` and `--association-version`. The tool records hashes and header metadata independently of these labels.

### Trace one result

```bash
gokit explain --run benchmark_results/tutorial/batch \
  --study-id set_a --go-id GO:9900001
```

The command verifies the selected table and all recorded inputs, rebuilds the graph, repeats the selected study's complete correction family and reports a path for each supporting direct term. The original inputs must remain available. Use `--json` for workflows or `--no-replay` for a labeled table-only check. Keep the manifest and sources together. Checksums detect changed bytes given a trusted manifest.

### Compare multiple studies

Use a two-column TSV without a header containing a unique study ID and a path relative to the list. All studies use the same population, ontology and settings. Each study has its own correction family.

```bash
d=examples/mini
gokit enrich --studies "$d/studies.tsv" --population "$d/population.txt" \
  --assoc "$d/positive.tsv" --obo "$d/toy.obo" --relationships is_a,part_of \
  --out results/batch --compare-terms --group-identical \
  --compare-semantic --semantic-min-padjsig 0.05 --cluster-studies
gokit plot --input results/batch/all_studies.tsv --kind study-heatmap \
  --out results/studies.pdf
```

The table `term_comparison.tsv` distinguishes overrepresentation, depletion, unselected rows (`.`) and untested terms (`NA`). A difference in selection is descriptive. It does not test for a difference between studies. `term_groups.tsv` maps terms with exactly the same annotated population members within an aspect to a single display representative. It preserves all tests. `study_clusters.tsv` records an average-linkage hierarchy for nonempty Jaccard, Lin or Wang profiles. [See how to interpret the merges](docs/methods.rst).

## Analysis choices

- **Inputs.** Read id2gos, GAF, GPAD and NCBI gene2go, including gzip-compressed associations. Exclude negated annotations. Evidence filters use the source vocabulary. Explicitly choose the identifier style when necessary.
- **Graph.** Resolve alternative IDs, omit obsolete and unknown terms, and propagate through `is_a` by default. Request `is_a,part_of` explicitly or use `--no-propagate-counts` for direct associations.
- **Statistics.** The default is an inclusive, probability-ordered two-sided Fisher test. Both one-sided alternatives retain zero-hit terms. The default Benjamini–Hochberg adjustment spans all eligible population terms in the chosen aspects within a study. BY, Holm, Bonferroni and unadjusted output are also available. Direction describes the observed frequency relative to the population.
- **Comparison.** Jaccard uses expanded term sets. Resnik, Lin and Wang use pooled best matches between selected terms. Choose a direction and a maximum adjusted p-value explicitly for interpretation. Similarity does not establish biological equivalence.
- **Output.** Modern TSV and JSONL retain full floating-point precision. `--store-items always` includes genes in JSONL and Parquet. The schema 2 manifest lists input and output checksums. A dry run validates inputs and records settings.

## Research materials

The [methods paper](paper/manuscript.pdf) follows one enrichment result back to its contributing genes. A second experiment replaces one unannotated gene with another. The result table stays identical and the replay flags the changed file. Read the [supporting methods](paper/supplementary/README.md) and [critical review](docs/CRITICAL_REVIEW.md) for the limits of these examples.

To reproduce the public analyses, simulations, figures and tables, install the [research dependencies](paper/README.md) and run `python paper/scripts/reproduce.py`. The [completion record](docs/COMPLETION.md) links each research milestone to its evidence. These materials are included in the research checkout.

## Verification and citation

Run `python -m pytest` from the checkout after installing the development extras. The [benchmark protocol](benchmarks/PROTOCOL.md), [input sources](benchmarks/DATA.md), [validation scripts and results](benchmarks/) and [paper materials](paper/README.md) document the evidence and limits. For a local site build, install `docs/requirements.txt` and run `sphinx-build -W docs build/html`.

gokit is maintained by [Jacob L. Steenwyk](https://jlsteenwyk.com/). Cite the exact source revision using [CITATION.cff](CITATION.cff) and acknowledge the GO release and association providers [as requested by the consortium](https://geneontology.org/docs/go-citation-policy/). Software is [MIT licensed](LICENSE.md). Public data retain the terms of their respective sources.
