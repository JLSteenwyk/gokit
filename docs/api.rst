Python API
==========

The CLI writes manifests and verifies original sources. The in-process API
below is useful for repeated analyses with a fixed sampling frame. Preserve
input versions and parameters yourself when using it directly.

.. code-block:: python

   from pathlib import Path
   from gokit.core.inputs import InputSettings, prepare_inputs

   d = Path("examples/mini")
   run = prepare_inputs(
       {"population": d / "population.txt",
        "association": d / "positive.tsv",
        "obo": d / "toy.obo",
        "study:a": d / "a.txt",
        "study:b": d / "b.txt"},
       InputSettings(relationships=("is_a", "part_of")),
       cache_dir=Path("benchmark_results/api-cache"),
   )
   for name, genes in run.studies.items():
       rows = run.runner.run_study(
           study_genes=genes, namespace_filter="all",
           test_direction="both", method="fdr_bh", store_items=True,
       )
       assert len(rows) == 7
       print(name, rows[0].go_id, rows[0].p_adjusted)

Preparation
-----------

Use a mapping containing ``population``, ``association``, ``obo``, and
``study`` for a single study or ``study:<id>`` keys for a batch.
Inspect ``run.diagnostics``, ``run.direct`` and ``run.graph``.
Treat the prepared mapping and gene sets as read-only. Rebuild if the
background, relations or associations change.

.. autoclass:: gokit.core.inputs.InputSettings

.. autofunction:: gokit.core.inputs.prepare_inputs

Inference
---------

The low-level runner uses exactly the supplied mapping. It performs no
additional propagation or alias resolution. It intersects a study with
the supplied population. An empty intersection raises ``ValueError``.

.. autoclass:: gokit.core.enrichment.OraRunner
   :members: run_study
   :undoc-members:

.. autofunction:: gokit.core.enrichment.run_ora

Pass integer counts, including NumPy integer scalars. Keep original
probabilities at full precision before adjusting them. Rounding or using
reduced-precision input can change decisions near an inclusive cutoff.

.. autofunction:: gokit.core.stats.fisher_probability

.. autofunction:: gokit.core.stats.adjust_pvalues

Comparisons
-----------

Input terms are the selected original terms for each study. For information
content measures pass propagated counts, even when the enrichment used
direct annotations. Supply typed parents and the subset of ``part_of`` edges
for Wang similarity.

.. autoclass:: gokit.core.semantic.StudyTermSet

.. autofunction:: gokit.core.semantic.pairwise_semantic_similarity

.. autoclass:: gokit.core.clustering.Merge

.. autofunction:: gokit.core.clustering.average_linkage
