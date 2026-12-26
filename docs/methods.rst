What is tested
==============

Sampling frame and table
------------------------

Let :math:`N` be the number of distinct eligible population IDs after
normalization, :math:`n` the number of distinct study IDs in that population,
:math:`K` the number of population genes assigned a term, and :math:`x`
its study count. A gene counts at most once for a given term, even when
there are several evidence codes, paths or direct annotations. Genes lacking
any annotations contribute to :math:`N` and possibly :math:`n`.

.. list-table:: Counts for one term
   :header-rows: 1
   :stub-columns: 1
   :class: term-counts

   * - Genes
     - With term
     - Without term
   * - Study
     - :math:`x`
     - :math:`n-x`
   * - Remainder
     - :math:`K-x`
     - :math:`N-K-n+x`

The expected count under uniform sampling without replacement is
:math:`nK/N`. Fold enrichment is :math:`(x/n)/(K/N)`. Direction is
``over``, ``under`` or ``equal`` according to the sign of :math:`Nx-nK`.
Under a prespecified one-sided test, nonsignificant rows may point
the other way.

Changing coverage, gene length, expression level or unequal detectability
can make uniform selection implausible. Define eligibility before the
study list and preserve that rule. Use an analysis that models selection
probabilities if required. See the
`GO guide <https://geneontology.org/docs/go-enrichment-analysis/>`_
and `Young et al. (2010) <https://doi.org/10.1186/gb-2010-11-2-r14>`_.

Fisher alternatives and precision
---------------------------------

For feasible integers from :math:`\max(0,n+K-N)` to :math:`\min(n,K)`,
the conditional mass is

.. math::

   f(k) = \frac{\binom{K}{k}\binom{N-K}{n-k}}{\binom{N}{n}}.

* ``both`` or ``two-sided`` sums :math:`f(k)` over outcomes with
  :math:`f(k)\leq f(x)`. This is the probability ordering used by
  `SciPy <https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.stats.fisher_exact.html>`_
  and `R <https://stat.ethz.ch/R-manual/R-devel/library/stats/html/fisher.test.html>`_.
* ``over`` sums the inclusive upper tail. ``under`` sums the inclusive lower
  tail. Specify a directional question before examining the observations.
* ``legacy`` selects a tail from the effect. ``legacy-over`` tests only
  positive study counts using an upper tail. Use these for historical
  comparisons. See :doc:`migration`.

The implementation canonicalizes margins by exchanging rows or columns
and transposing the table, reversing a one-sided alternative as needed.
It uses integer weights with a common denominator. Consecutive weights
satisfy

.. math::

   w(k+1) = w(k)\frac{(K-k)(n-k)}{(k+1)(N-K-n+k+1)}.

For two-sided inference, unimodality makes the strictly more probable
outcomes a contiguous interval. The implementation sums that interval
from the observed count toward and through the mode and subtracts its
**integer** weight from the denominator. Equal weights remain in the
p-value. For a one-sided alternative the shorter tail can be summed
directly or subtracted. The final ratio is a binary64 float. A zero raw
value indicates underflow, recorded in the run notes. Threshold decisions
may differ at floating-point boundaries. Keep the original results and
compare unrounded adjusted values.

Families and multiple testing
-----------------------------

A study tests all terms with at least one annotated population member in
the selected namespace after propagation, including terms without study
hits. With ``--namespace all``, BP, MF and CC form one family per study.
A run restricted to BP can yield different adjusted values from a plot
filtered to BP after testing all aspects.

For :math:`m` sorted probabilities, Benjamini–Hochberg (BH) uses
:math:`q_i=\min(1,\min_{j\ge i}mp_j/j)`. Benjamini–Yekutieli (BY)
multiplies the untruncated terms by :math:`\sum_{j=1}^m 1/j`.
Bonferroni uses :math:`\min(1,mp_i)` and Holm uses
:math:`\min(1,\max_{j\le i}(m-j+1)p_j)`. The ``none`` option preserves
raw values. Selection uses adjusted p less than or equal to ``--alpha``.
No correction across studies is implied.

BH is justified under independence and certain positive dependence
conditions. Overlapping GO annotations need not meet those assumptions.
BY is more conservative and permits arbitrary dependence with valid
marginal probabilities. Holm and Bonferroni address familywise error.
See `Benjamini and Hochberg <https://doi.org/10.1111/j.2517-6161.1995.tb02031.x>`_
and `Benjamini and Yekutieli <https://doi.org/10.1214/aos/1013699998>`_.

Ontology inheritance
--------------------

Use active primary IDs, resolving unambiguous alternate IDs. Obsolete
and unknown terms are excluded. No automatic ``replaced_by`` decision
is made. Propagation adds all reachable parents under the selected
edges. The default is ``is_a``. Request ``--relationships is_a,part_of``
to add part–whole inheritance. ``--relationships part_of`` alone follows
only part–whole edges. Regulation and ``has_part`` are excluded. See the
`GO relationship reference <https://geneontology.org/docs/ontology-relations/>`_.

A shared ancestor counts once per gene. Missing active parents and cycles
are errors. Cross-aspect edges are reported for inspection. The tool
does not infer extra relations from logical definitions. A GO basic
graph and a projected subset can differ. A GO Slim file does not
automatically map annotations from a complete ontology.

Semantic comparisons
--------------------

The direction defaults to overrepresentation, or underrepresentation for
an ``under`` test. The maximum adjusted p-value defaults to **no cutoff**.
Use ``--semantic-min-padjsig 0.05`` to select adjusted p at most 0.05.
This threshold and the plot threshold can differ from ``--alpha``.

For term :math:`t` let :math:`A(t)` include the term itself and all its
ancestors. Let :math:`E(S)` be their union for a term set :math:`S`.

**Jaccard** is :math:`|E(S)\cap E(T)|/|E(S)\cup E(T)|`.
The pair summary also gives raw and expanded sizes. The following
three measures score the original selected terms using their ancestors.

**Resnik** uses natural-log information content :math:`I(t)=\log(N/K_t)`
with propagated population counts, even for direct-only enrichment.
The score is the highest information content among common ancestors,
or zero if there is none. It can exceed one. The root can have positive
information content when some population members lack annotations to
that aspect. See `Resnik (1995) <https://ijcai.org/proceedings/1995/59>`_.

**Lin** divides twice the Resnik score by :math:`I(s)+I(t)`.
For a zero denominator the score is one for identical terms and zero
otherwise. Distinct terms can score one when their information content
equals that of a common ancestor.
See `Lin (1998) <https://mlanthology.org/icml/1998/lin1998icml-information/>`_.

**Wang** assigns each term a contribution of one to itself. An ancestor's
contribution :math:`v_t(a)` is the largest product of edge weights along
a path from :math:`t`, with 0.8 for ``is_a`` and 0.6 for ``part_of``.
The numerator is the sum of both contributions over common ancestors.
Divide by the sum of all contributions in the two profiles.
See `Wang et al. <https://doi.org/10.1093/bioinformatics/btm087>`_.

For a termwise score :math:`s` use pooled row and column maxima

.. math::

   \frac{\sum_{a\in S}\max_{b\in T} s(a,b)
       + \sum_{b\in T}\max_{a\in S} s(a,b)}{|S|+|T|}.

This weights each selected term equally. Tied matches choose the first
lexical target, with self-pairs used for identical sets. ``--semantic-top-k``
limits displayed matches, leaving the score intact. Jaccard has no
termwise best matches. Any comparison involving an empty set scores zero,
including an empty diagonal. If every set is empty, analysis writes the
enrichment results and skips the similarity files.

Interpretation and cost
-----------------------

The comparison table flags selections in one, several or all studies,
preserving direction. Grouping uses exact equality of population member
sets within an aspect and picks a representative with the most ancestors,
then the lowest GO ID. This display rule makes no assertion of semantic
equivalence. Every original term remains in the correction and mapping.

The algorithms are single-process. The graph cache stores ancestor sets.
Dense graphs and wide hypergeometric supports require more time or memory.
A termwise comparison of sets of sizes :math:`u` and :math:`v` may require
:math:`uv` scores. Limit the semantic input lists intentionally. Item lists
can dominate storage. The default tables omit them and replay computes
supporting evidence on request.

Clustering study profiles
-------------------------

Use ``--cluster-studies`` with ``--compare-semantic`` to write
``study_clusters.tsv``. Specify the subset of terms, direction and
maximum adjusted probability before interpreting the tree.
Jaccard, Lin and Wang similarities support dissimilarity
:math:`d(i,j)=1-s(i,j)`. Resnik can exceed one and is excluded.
Empty profiles provide no evidence of similarity. They are listed
separately, with status ``excluded_empty`` and no node index.

The tree uses average linkage. If :math:`A` and :math:`B` merge,
the dissimilarity of their union to a third group :math:`C` is

.. math::

   d(A\cup B,C) =
   \frac{|A|\,d(A,C) + |B|\,d(B,C)}{|A|+|B|}.

Each pair of original studies therefore contributes equal weight.
At each step choose the smallest dissimilarity. Equal distances use
the two groups' smallest study IDs in lexical order. Tied merges can
appear in another order in other software. This procedure defines a
descriptive hierarchy. The heights are dissimilarities and convey
no uncertainty or significance. A tree with identical profiles may
have zero-height merges.

Read the ``leaf`` rows first. Node numbers start at zero in lexical
study order. Each subsequent ``merge`` row points to two existing
nodes and reports the average dissimilarity and combined study count.
The last merge spans the nonempty profiles. With fewer than two such
profiles, no merge is possible. The table uses the full precision of
the saved similarity matrix, including when a legacy test is requested.
The priority queue needs quadratic storage and at most
:math:`O(n^2\log n)` time for :math:`n` studies after computing
similarities. See the
`SciPy average-linkage specification <https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.cluster.hierarchy.linkage.html>`_
for a comparator.
