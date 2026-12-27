An enrichment analysis you can check
=====================================

The files in ``examples/mini/`` use fictional genes, names and GO identifiers.
The exercise tests whether eight selected genes are enriched for an
assembly process. It also shows why selection, annotation and statistical
evidence should be inspected separately.

.. _1-install-from-this-checkout:

1. Install gokit
-----------------------------

Download the `example files (ZIP) <gokit-example.zip>`_ or use the
`v0.2.0 source tree <https://github.com/JLSteenwyk/gokit/tree/v0.2.0>`_.
Open a terminal in the folder containing ``examples/`` and create an
isolated environment with Python 3.10 or newer.
The commands below use Bash. Windows users can run the demonstration
in WSL or activate the virtual environment in PowerShell using
``.venv\Scripts\Activate.ps1`` and replace shell variables with file paths.

.. code-block:: bash

   python -m venv .venv
   source .venv/bin/activate
   python -m pip install gokit==0.2.0
   gokit --version

The installed version should be |release|. Use ``python -m pip install 'gokit[io]==0.2.0'``
if you need Parquet. For a single executable walkthrough use
``bash examples/mini/run.sh``. The detailed steps below use a separate
output directory so you can compare them.

2. Check who could have entered the study
-----------------------------------------

The population contains 40 genes. The associations file maps 38 of them
to one or more terms. The two with no annotation remain eligible. In a real
experiment define eligibility before looking at GO results, for example by
assay coverage or a prespecified expression filter. Extra unmeasured genes
can change both the expected count and the tested family.

.. code-block:: bash

   d=examples/mini
   out=benchmark_results/walkthrough
   mkdir -p "$out"
   common=(--population "$d/population.txt" --assoc "$d/positive.tsv"
           --obo "$d/toy.obo" --relationships is_a,part_of
           --cache-dir "$out/cache")
   gokit validate --studies "$d/studies.tsv" "${common[@]}" --json

Expect 40 effective IDs, 38 annotated, seven eligible terms, one resolved
alternative identifier and no out-of-population study genes. Check the
same fields on real data, especially for an unexpectedly low mapping
rate. The option ``--strict`` turns warnings into errors. An enrichment
dry run writes a manifest without testing.

3. Test a single list
---------------------

.. code-block:: bash

   gokit enrich --study "$d/a.txt" "${common[@]}" --out "$out/a"
   head "$out/a.tsv"
   gokit explain --run "$out/a" --go-id GO:9900001

Eight of eight study genes support assembly. In the full population
eight of 40 have this term, so the expected count is 1.6 and the fold
enrichment is 5. The table has rows for the study and the remaining
population and columns for presence and absence of the term.

.. list-table::
   :header-rows: 1

   * - Group
     - With term
     - Without term
   * - Study
     - 8
     - 0
   * - Remainder
     - 0
     - 32

The two-sided p-value is about 1.30 × 10⁻⁸. The adjusted value is
4.55 × 10⁻⁸ over seven tests. Gene ``g01`` has the broad annotation
directly and also carries a child term through an alternate ID. The
other seven genes reach assembly only through ``is_a``. Each gene counts
once. In contrast, zero study genes have disassembly (``GO:9900003``),
which occurs in 30 of 40 population genes. Its significant depletion
would be missed by discarding terms with no study hits.

4. Compare studies
------------------

Each line of ``studies.tsv`` contains an ID, a tab and a path relative
to the list. The file has no header. The common population and ontology
make the rows comparable. Each study has a separate adjustment.

.. literalinclude:: ../examples/mini/studies.tsv
   :language: text

.. code-block:: bash

   gokit enrich --studies "$d/studies.tsv" "${common[@]}" \
     --out "$out/batch" --compare-terms --group-identical \
     --compare-semantic --semantic-min-padjsig 0.05 --cluster-studies
   cat "$out/batch/term_comparison.tsv"
   cat "$out/batch/semantic_pair_summary.tsv"
   cat "$out/batch/study_clusters.tsv"
   gokit report --run "$out/batch"

* Transport (``GO:9900005``) is overrepresented in all three studies.
  Surface patch is shared by set B and the mixed set. A dot means the
  term was tested but unselected. ``NA`` means no test was available.
* After propagation, assembly and scaffold assembly have identical
  population members. ``term_groups.tsv`` chooses scaffold assembly as
  the representative because it has more ancestors. Both rows remain
  among the 21 tests across the three families.
* The overrepresented profiles of set A and set B share one of five
  terms in their expanded union, giving Jaccard similarity 0.20.
  Set B and the mixed study have identical expanded sets despite
  having different raw selections. See :doc:`methods`.
* Read the leaf indices in ``study_clusters.tsv``. Mixed (0) and set B (2)
  merge at zero dissimilarity. Their group (3) joins set A (1) at 0.8.
  If a study has no selected terms, look for ``excluded_empty``.
* Differences in significant terms can result from unequal sample sizes
  or sampling error. To establish a difference, fit a model or use a
  test designed for the comparison and the dependence between lists.

5. Plot and replay
------------------

.. code-block:: bash

   gokit plot --input "$out/batch/all_studies.tsv" \
     --kind study-heatmap --out "$out/studies.pdf"
   gokit plot --input "$out/batch/all_studies.tsv" \
     --kind term-bar --study-id set_a --out "$out/a.svg"
   gokit plot --input "$out/batch/semantic_similarity.tsv" \
     --kind semantic-network --min-similarity 0.1 --out "$out/network.png"
   gokit explain --run "$out/batch" --study-id set_a \
     --go-id GO:9900001 --json > "$out/evidence.json"

The JSON should say ``"verification": "replayed"``. Read ``gene_sources``
and ``paths`` together. An empty path denotes a direct association.
A path is one shortest witness for a source term. Other valid paths
may exist. The original annotations are needed to inspect references
and evidence codes.

6. Save the run
---------------

Keep the inputs, each listed study, the ontology, the output directory,
the adjacent ``batch.manifest.json`` and the software revision. Preserve
their relative locations. Record the source GO DOI and association release
with ``--go-doi`` and ``--association-version`` when available. A table-only
check with ``--no-replay`` is labeled ``output-only``. The default replay
also rebuilds the selected study's statistical results.

For an application to measured fly expression and plant and yeast gene
sets, follow ``benchmarks/DATA.md`` in the checkout.
