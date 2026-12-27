How to cite gokit
=================

For the analysis described here, cite Jacob L. Steenwyk, *gokit*, version
|release|, `GitHub release v0.2.0 <https://github.com/JLSteenwyk/gokit/releases/tag/v0.2.0>`_.
The `citation file <https://github.com/JLSteenwyk/gokit/blob/v0.2.0/CITATION.cff>`_
provides the author, ORCID, version and license.

Methods and supporting data
---------------------------

Steenwyk JL. `gokit: A reproducible command-line toolkit for Gene Ontology enrichment analysis and comparative functional profiling <https://github.com/JLSteenwyk/gokit/blob/v0.2.0/paper/manuscript.pdf>`_.
Methods preprint distributed with v0.2.0. It has not been peer reviewed.

* `Supplementary methods and tables <https://github.com/JLSteenwyk/gokit/blob/v0.2.0/paper/supplementary/Supplementary_material.pdf>`_
  describe statistical validation, reference comparisons and performance measurements.
* `Reproduction instructions <https://github.com/JLSteenwyk/gokit/tree/v0.2.0/paper>`_
  cover the environment, analysis scripts and figure generation.
* `Data sources and transformations <https://github.com/JLSteenwyk/gokit/blob/v0.2.0/benchmarks/DATA.md>`_
  identify the fly, plant and yeast inputs.

What should I report?
---------------------

Report the installed version from ``gokit --version``, the selection rule
for the study and background, and the identifiers used to join the files.
Cite the `Gene Ontology Consortium <https://geneontology.org/docs/go-citation-policy/>`_
and the annotation provider. Record the release and filters for each input.

Specify the propagation edges, GO aspects, test alternative, correction
method and threshold. Keep the run manifest with the original files so a
collaborator can :doc:`replay the result <tutorial>`. See the
:doc:`statistical methods <methods>` for the definitions.

Which release was tested?
-------------------------

The `v0.2.0 tag <https://github.com/JLSteenwyk/gokit/tree/v0.2.0>`_
points to ``ad4b2784dd267490e2107def67b69979da072f01``.
The `PyPI distributions <https://pypi.org/project/gokit/0.2.0/#files>`_
match the `release checksums <https://github.com/JLSteenwyk/gokit/blob/v0.2.0/paper/results/release.json>`_.
The :doc:`migration guide <migration>` explains the change in default inference.
