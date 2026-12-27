gokit
=====

**Which genes support an enrichment result?** gokit takes one or more lists
of genes, an eligible population, local Gene Ontology (GO) annotations and
an OBO file. It tests each term, compares study profiles and can reconstruct
the genes, paths and correction family behind a result.

This documentation describes the |release| source tree used for the gokit preprint.
The default Fisher test changed after the 0.1 series. Read the
:doc:`migration guide <migration>` before comparing earlier results.

Start with an offline example
-----------------------------

Use Python 3.10 or newer from the root of this checkout. Install dependencies
once. The example makes no requests to data services.

.. code-block:: bash

   python -m venv .venv
   source .venv/bin/activate
   python -m pip install .
   gokit --version
   bash examples/mini/run.sh

.. figure:: _static/img/figures/tutorial_heatmap.png
   :width: 95%
   :alt: Six selected terms in three fictional studies. Transport is enriched in all three. Disassembly is depleted only in set A.

   The symbol gives the direction of a selected term. Shading gives the
   magnitude of the negative base-ten logarithm of its adjusted p-value.
   A dot indicates a tested row that was not selected.

.. toctree::
   :maxdepth: 2
   :caption: Analysis

   tutorial
   methods
   advanced/index
   api
   frequently_asked_questions/index

.. toctree::
   :maxdepth: 1
   :caption: Project

   migration
   change_log/index
   about/index
   other_software/index

The source checkout also includes a validation protocol, raw comparison
tables, figures, public input checksums, a preprint, and its supplement.
See ``benchmarks/README.md`` and ``paper/README.md`` locally.
