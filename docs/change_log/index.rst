.. _change_log:

Change log
==========

0.2.0.dev0 (unreleased)
-----------------------

* Replaced data-dependent tail choice with probability-ordered two-sided
  inference. Defined populations, one-sided families, ties, zero hits and
  compatibility modes. See :doc:`../migration`.
* Converted fixed-width integer counts before Fisher computations and
  used binary64 arithmetic for adjustments in the Python interface.
* Warned about population IDs shared by several annotation databases
  when dropping the database prefix. Strict validation rejects them.
* Corrected GAF/GPAD and gene2go membership handling, normalized alternative
  GO IDs, added evidence filters and honored typed inheritance options.
* Added shared diagnostics, full-family explanation, directional comparison
  tables, identical-member mappings and a signed heatmap.
* Defined semantic set aggregation, propagated information content and
  handling of empty sets. Added independent reference checks.
* Added optional average-linkage clustering of nonempty studies and
  full-precision similarity tables for current workflows.
* Added per-input and per-output checksums, effective settings, a common
  version source and a portable schema 2 manifest. Upgraded the graph cache.
* Added public and synthetic benchmarks, a reproducible tutorial and API
  reference. No package release has been made for these changes.

0.1.4 through 0.1.7
--------------------

Packaging metadata, Python 3.10 compatibility, installation instructions
and badges changed. The software version embedded in some 0.1.6 and
0.1.7 runs may differ from the installed distribution.

0.1.1 through 0.1.3
--------------------

Early releases implemented single and batch enrichment, multiple-testing
adjustment, semantic comparisons, caching, manifests, reports, file
readers and plotting. The 0.1.3 release made plotting dependencies
part of the core installation and added example figures.
