FAQ and troubleshooting
=======================

What does gokit test?
---------------------

gokit tests whether a study list has more or fewer genes assigned to a
Gene Ontology term than expected under uniform sampling from the supplied
population. Version 0.2.0 uses a two-sided Fisher test and Benjamini–Hochberg
adjustment by default. Each study has its own family of tests, including
terms present in the population with zero study hits. See :doc:`../methods`.

Which files do I need for GO enrichment?
----------------------------------------

Supply a gene list, an eligible background population, a gene-to-GO
association file and an ontology in OBO format. gokit reads GAF, GPAD,
gene2go and ID-to-GO mappings. Run ``gokit validate`` with the same inputs
to check identifier overlap before testing. See the
:doc:`command reference <../advanced/index>` for format details.

How should I choose a background population?
--------------------------------------------

Include the genes that could have entered the study list. For example,
if a screen tested only expressed genes, use the genes that passed the
expression filter. Adding untested genes can change the expected count
and which terms enter correction. The :doc:`tutorial <../tutorial>`
shows why eligible genes without annotations stay in the denominator.

Why are few or no genes annotated?
----------------------------------

Compare the IDs in the population, study and mapping files literally.
Check the database, taxon, feature level, prefixes and leading zeros.
GPAD 2 uses qualified object IDs, while GAF defaults to local IDs.
Choose an explicit ``--assoc-format`` or ``--assoc-id`` if needed.
Look at ``gokit validate --json`` for normalization losses, malformed
rows, excluded annotations, coverage and obsolete IDs. Avoid deleting
unannotated genes just to increase significance.

Why do I see a missing-parent or cycle error?
---------------------------------------------

A truncated export can reference terms outside its subset. Download
a matching GO basic file, check the release metadata, and review the
selected edges. A hand-edited graph may contain a cycle. A cache is
keyed by source content and relationship policy. An unreadable cache
can be discarded and rebuilt in a writable ``--cache-dir``.

What if no rows are selected?
-----------------------------

Inspect the full table and effective family size. A small study may
have little power. A directional plot or semantic output may be skipped
when there are no selected terms. Keep the original threshold and explain
the finding. If you explore a different cutoff, label it exploratory.
Use the manifest's output list to distinguish the current artifacts
from files left by a previous run.

How can the study have zero hits and a small p-value?
-----------------------------------------------------

If a term is common in the eligible population, observing none can be
unexpected under random sampling. Two-sided and lower-tail tests can
detect this. The direction is relative to the supplied population,
without implying evolutionary loss or transcriptional repression.

Why do two tools disagree?
--------------------------

Start with one term. Compare the four cells, mapping vocabulary, evidence
exclusions, graph release and propagation. Then compare the exact
alternative, number of tests, correction and threshold. A count difference
cannot be repaired by changing a p-value adjustment. A displayed 0.05 can
lie just above or below the cutoff. See :doc:`../migration`.

Why did a comparison change when I filtered the plot?
-----------------------------------------------------

Plot filters affect presentation. ``--namespace`` at enrichment time
changes which tests enter adjustment. ``--semantic-namespace`` and
``--semantic-min-padjsig`` select rows for similarity after adjustment.
For a study heatmap give the full batch table to ``gokit plot`` and keep
``--direction both``. All selected rows can still have the same sign.
A term selected in one study and unselected in another does not prove
a difference between the studies.

What does a replay error mean?
------------------------------

First confirm the manifest belongs to the output and all paths are still
valid relative to it. Reload the original files including the original
batch list. A changed newline can change the checksum. Preserve changed
data separately and create a fresh run for those inputs. Use
``--no-replay`` only for a verified table without evidence reconstruction.

How do I reduce runtime and memory?
-----------------------------------

Reuse a cache on local disk. Use a batch for a shared background. Omit
gene lists unless needed and use replay for individual terms. For large
similarity analyses, choose an aspect and threshold before comparing
term pairs. A warm cache still parses associations and counts genes.
The size and structure of the graph influence whether it saves time.

How do I install on a machine without network access?
-----------------------------------------------------

On a connected machine with matching Python and platform, prepare a
wheel directory with ``python -m pip wheel . --wheel-dir wheelhouse``.
Transfer it, the example files and the exact input data. Install with
``python -m pip install --no-index --find-links wheelhouse gokit``
in an empty environment. Use ``python -m gokit --version`` to confirm
the active interpreter and package.
