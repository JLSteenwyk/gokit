Migrating from 0.1
==================

Preserve the old results, inputs, environment and command. Record the
installed distribution version with ``python -m pip show gokit``. The
audited 0.1.7 distribution wrote 0.1.5 into manifests. Use the package
record or a source revision to disambiguate old runs.

Default inference has changed
-----------------------------

With 6 annotated genes among 12, a study of 4 can contain 0 to 4 hits.
The numbers of subsets with each possible count are 15, 120, 225, 120
and 15. With four hits, the old choice of an upper tail was 15/495,
about 0.030303. The probability-ordered two-sided test includes both
extremes and gives 30/495, about 0.060606. At 0.05, a post hoc choice
would reject 30 of 495 equally likely subsets under this null.

.. list-table::
   :header-rows: 1
   :widths: 25 35 40

   * - Old setting
     - New analysis
     - Historical comparison
   * - ``both`` (default)
     - ``both`` or ``two-sided``, fixed probability ordering
     - ``legacy``, observed-direction tail
   * - ``over``
     - ``over``, all population terms
     - ``legacy-over``, only terms hit in the study
   * - ``under``
     - ``under``, all population terms
     - Same tail. The direction label now describes the observed effect.

One-sided alternatives require a prespecified question. Recalculate
each complete family from the original data. Do not double a historical
one-sided p-value to reconstruct two-sided significance. Legacy modes
retain six-significant-digit TSV formatting. The annotation corrections
still apply, so exact replication of older errors may require the
old release itself.

Other changes that can affect conclusions
-----------------------------------------

* GAF, GPAD and gene2go negations are excluded. GPAD 2 uses a qualified
  first-column ID. Choose ``--assoc-id local`` for a local population
  only after checking identifier collisions.
* Alternative IDs resolve to active primaries. Unknown and obsolete
  assignments are excluded and reported. ``--relationships`` now controls
  the graph used in both counting and similarity. Regenerate caches.
* Invalid and disjoint studies fail. Study paths resolve relative to the
  list. Conflicting current-directory paths must be made unambiguous.
* Overlap Jaccard expands the selected terms. Resnik, Lin and Wang compare
  original terms with pooled best matches. Empty comparisons score zero.
  Information content always uses propagated population frequencies.
  Set ``--semantic-min-padjsig`` deliberately.
* Use new output prefixes. Modern TSV retains unrounded values, and
  equal frequencies have their own label. Store the schema 2 manifest
  with all inputs. Older JSONL results support standalone inspection
  only. Old metadata do not identify all inputs or permit verified replay.

For a legacy script that took study, population and associations as
positional arguments, name the files and ontology explicitly.

.. code-block:: bash

   gokit enrich --study study.txt --population population.txt \
     --assoc association.txt --assoc-format id2gos \
     --obo go-basic.obo --out results/current
