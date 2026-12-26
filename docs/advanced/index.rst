Command and file reference
==========================

Run ``gokit --help`` or ``python -m gokit --help``. The argument summaries
below come from the installed source parser at documentation build time.
The equivalent console aliases are ``gk_validate``, ``gk_enrich``,
``gk_explain``, ``gk_plot``, ``gk_report`` and ``gk_download``.

Input files
-----------

Use one identifier per non-comment line in UTF-8 population and study
files. Empty lines and lines beginning with ``#`` are skipped. Use the same
identifier system throughout. Duplicates collapse into sets. A study is
intersected with the effective population. A disjoint study is an error.
Every remaining gene belongs to its denominator whether or not annotated.

Batch lists have one path per line or a unique study ID, tab, and path.
There is no header. Missing IDs default to the filename stem. Keep IDs
short and avoid path separators. Relative paths are resolved beside the
list with a fallback to the working directory for old lists. If two
different files would match, provide an absolute path.

The automatic ID mode uses integers only when that increases overlap
without dropping or merging population or association IDs. Use
``--id-type str`` to preserve significant leading zeros. Explicit
``--id-type int`` normalizes signed decimal strings and can merge IDs
or remove nonnumeric IDs. Check the normalization losses in validation.

Association formats
-------------------

Plain text and gzip-compressed association files are supported. Set
``--assoc-format`` explicitly for ambiguous or headerless files. The reader
checks the fields required for enrichment. It is not a full validator of
every field in the upstream interchange specifications.

.. list-table::
   :header-rows: 1
   :widths: 18 38 44

   * - Format
     - Identifier and GO field
     - Positive membership rule
   * - id2gos
     - First token and remaining GO IDs
     - Whitespace, comma or semicolon separation. No evidence or negation fields.
   * - GAF 2.x
     - Local ID in column 2, term in 5
     - Exclude NOT in column 4. Evidence in 7.
   * - GPAD 1.x
     - Database and local ID in columns 1–2, term in 4
     - Exclude NOT in column 3. Evidence in 6.
   * - GPAD 2.0
     - Qualified object in column 1, term in 4
     - Negation in 2 and relation in 3. Evidence in 6.
   * - NCBI gene2go
     - GeneID in column 2, term in 3
     - Exclude NOT in qualifier column 5. Evidence in 4. Supply the correct taxon and population.

Use ``--assoc-id local`` or ``--assoc-id qualified`` to override GAF/GPAD
ID style. If a retained local population ID occurs under more than one
database prefix, validation reports the number and up to five examples.
Strict mode rejects this merge. Use matching qualified IDs in the study,
population and associations to keep them separate, or first reconcile
them using a curated mapping. For GAF, qualified means the literal database
and object ID joined by one colon. For example, database ``MGI`` and
object ID ``MGI:101757`` give ``MGI:MGI:101757`` in qualified mode and
``MGI:101757`` in local mode. In GPAD 2.0 the first colon separates the
database from the remainder. Check these strings against your lists.

GO identifiers use
``GO:`` followed by seven digits. Repeat annotations or multiple references
never multiply a gene's contribution to one term.

``--include-evidence EXP,IDA`` restricts a GAF to those codes.
``--exclude-evidence IEA,ND`` removes both codes. GPAD normally uses ECO
identifiers, which must be supplied literally. No evidence filtering is
applied by default. Removing a negated record does not erase independent
positive evidence for the same gene and term. An old split GPAD layout
with the header ``!gpa-version: 2.0`` is accepted with diagnostics. Prefer a
correct source header.

Source references include the `GAF specification <https://geneontology.org/docs/go-annotation-file-gaf-format-2.2/>`_,
`GPAD specification <https://geneontology.org/docs/gene-product-association-data-gpad-format/>`_
and `NCBI gene file descriptions <https://ftp.ncbi.nlm.nih.gov/gene/DATA/README>`_.

validate
--------

Use ``--json`` for counts, detected schemas, resolved aliases, losses,
malformed line numbers and warnings. Inspect coverage independently for
the population and each study. Treat unexpected low coverage as a reason
to investigate the input vocabulary.

.. command-help:: validate

enrich
------

Set ``--namespace`` to choose the family before testing. Inspect the
:doc:`statistical definitions <../methods>` before choosing a direction.
The procedure is deterministic. ``--seed`` is metadata for compatibility.
Nonzero ``--fdr-resamples`` is rejected.

.. command-help:: enrich

Output layout
~~~~~~~~~~~~~

For one study, ``--out path/run`` is a prefix. The default outputs are
``run.tsv``, ``run.summary.tsv``, ``run.jsonl`` and ``run.manifest.json``.
For a batch, ``--out path/run`` is a directory with ``studies/``,
``all_studies.tsv``, ``all_studies.jsonl`` and ``grouped_summary.tsv``.
The manifest is adjacent to the directory. A custom manifest path
overrides the default.

* Primary rows contain the GO ID, aspect, effect direction, study
  numerator and denominator, population numerator and denominator,
  raw p and adjusted p. TSV uses ``GO`` and ``NS`` where JSONL and
  Parquet use ``go_id`` and ``namespace``. Combined tables add
  ``study_id``. Sorted results use adjusted p, raw p, direction and GO ID.
* Choose ``--out-formats tsv,jsonl,parquet`` as needed. Summary tables
  accompany TSV. ``--store-items always`` adds sorted gene lists to
  JSONL and Parquet. The current ``auto`` and ``never`` omit them.
* ``--compare-terms`` writes ``term_comparison.tsv``. Selection counts
  either direction. Scope is unique for one study, shared for several,
  or all when every study selects the term. The signs need not agree.
* ``--group-identical`` writes ``term_groups.tsv`` or
  ``<prefix>.term_groups.tsv`` for a single study. All tests remain.
* ``--cluster-studies`` with ``--compare-semantic`` adds average-linkage
  merges in ``study_clusters.tsv`` for Jaccard, Lin and Wang. Empty
  profiles are excluded explicitly. See :doc:`../methods`.
* ``--compare-semantic`` writes ``semantic_similarity.tsv``,
  ``semantic_pair_summary.tsv`` and ``semantic_top_pairs.tsv`` if any
  terms pass. The last file is header-only for Jaccard. The display
  files round similarity scores to six decimals.
* The schema 2 manifest records checksums, software and dependency
  versions, source revision when available, CLI arguments, ontology
  metadata, effective policies, coverage and family sizes. Provenance
  fields such as time can differ even for identical numeric tables.
  Use a new prefix per analysis. Files left over from older runs are
  outside the new manifest.

explain
-------

Pass a prefix, batch directory, primary table or explicit manifest.
Specify ``--study-id`` for batch results. Replay checks the selected
output and every original input by hash before recomputing the selected
family. It checks a witness path from each contributing direct annotation
to the selected term. ``--no-replay`` checks only the selected output.
Standalone JSON and JSONL support row inspection with ``--result-json``.
These checks depend on a trusted manifest, which is not digitally signed.

.. command-help:: explain

plot
----

Use enrichment TSV for bar, direction summary and study heatmap plots.
Use the similarity TSV for networks. A heatmap needs at least two studies
and displays selected rows with signs. A network labels weights for
up to 12 displayed edges. Larger graphs are filtered by minimum weight
and maximum edge count. Line width is relative to the largest displayed
weight when scores exceed one. Resnik has no fixed upper bound. Plot
scores floor adjusted p at :math:`10^{-300}` for display. PNGs use
320 dpi. PDF and SVG retain vector labels. Image cells are rasterized.

.. command-help:: plot

report
------

The Markdown report summarizes top rows, counts and run metadata.
A schema 2 run can use TSV, JSONL or Parquet. Use the explanation
command for a full source replay.

.. command-help:: report

download
--------

Downloads current GO basic and generic slim OBO files. Existing destination
files are replaced after individual transfers complete. For reproducible
analysis retain these exact files, source identifiers and checksums.
Annotation files are obtained separately. See the
`GO download page <https://geneontology.org/docs/download-ontology/>`_.

.. command-help:: download
