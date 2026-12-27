.. _gokit:

Test gene lists for GO enrichment
=================================

.. container:: intro

   Use gokit to find enriched or depleted Gene Ontology (GO) terms,
   compare gene lists and trace each result to the genes behind it.

.. container:: action

   :doc:`Browse commands <advanced/index>`

.. _start-with-an-offline-example:

First analysis
--------------

Install `gokit 0.2.0 from PyPI <https://pypi.org/project/gokit/0.2.0/>`_
with Python 3.10 or newer. Download the `example files (ZIP) <gokit-example.zip>`_,
extract them and run these Bash commands in the folder containing ``examples/``.

.. code-block:: bash
   :class: first-command

   python -m pip install gokit==0.2.0
   cd examples/mini
   gokit enrich --study a.txt --population population.txt \
     --assoc positive.tsv --obo toy.obo --out result

Open ``result.tsv``. All eight study genes support the fictional assembly term
(``GO:9900001``). Only eight of the 40 background genes support it, so the
expected count is 1.6 and the fold enrichment is 5.
:doc:`Follow the tutorial <tutorial>` to inspect the evidence.

Explore the docs
----------------

.. container:: paths

   :doc:`Prepare your files <advanced/index>`
      Match gene identifiers, annotations and an OBO graph.

   :doc:`Interpret a result <methods>`
      Understand the background, Fisher’s exact test and adjusted probabilities.

   :doc:`Compare gene lists <tutorial>`
      Run a batch, inspect a heatmap and replay one term.

   :doc:`Use the Python API <api>`
      Reuse a population across studies in Python.

   :doc:`Troubleshoot a run <frequently_asked_questions/index>`
      Investigate missing annotations, zero hits and replay errors.

   :doc:`Cite gokit <citation>`
      Find the software release, methods preprint and study data.

Compare studies
---------------

The :doc:`batch tutorial <tutorial>` uses three fictional gene lists.
Transport is enriched in all three. Disassembly is depleted only in set A.

.. figure:: _static/img/figures/tutorial_heatmap.png
   :width: 95%
   :alt: Six GO terms across three studies, with transport enriched in all three and disassembly depleted in set A.

   Arrows show direction. Shading shows the negative base-ten logarithm
   of the adjusted p-value. Dots mark tested rows that were not selected.

Upgrading from 0.1? The default Fisher test changed in 0.2.0.
Read the :doc:`migration guide <migration>` before comparing runs.

.. toctree::
   :hidden:
   :caption: Get started

   Installation and first analysis <tutorial>
   Migration from 0.1 <migration>

.. toctree::
   :hidden:
   :caption: Reference

   Commands and input files <advanced/index>
   Statistical methods <methods>
   api

.. toctree::
   :hidden:
   :caption: Help

   FAQ and troubleshooting <frequently_asked_questions/index>

.. toctree::
   :hidden:
   :caption: Project

   citation
   About <about/index>
   Release notes <change_log/index>
   Related software <other_software/index>
