# Preprints.org technical note

The publication plan is a standalone **Preprints.org preprint**. Use the local **gokit v0.2.0** tag, the source distribution supplied with the study and the [release record](results/release.json) as the software reference. There is no journal submission, separate software deposit or software DOI in this plan. The bibliography retains the original identifiers for the data and methods used by the study.

## Platform and file choices

Checked on 27 December 2026. [Preprints.org](https://www.preprints.org/about) is free to use. Its [author instructions](https://www.preprints.org/instructions-for-authors) list Technical Note among the accepted formats. Screening and posting do not constitute peer review. No acceptance, posting date, DOI or public release URL has been assigned here.

- Use the [editable Word manuscript](manuscript.docx) as the primary source. It contains the three figures, a native table, editable equations and a numbered bibliography. The [reading PDF](manuscript.pdf) provides an independent rendering. For a LaTeX submission instead, include [manuscript.tex](manuscript.tex), [references.bib](references.bib) and the three PDF graphics in `figures/`. The generated TeX already contains the formatted bibliography.
- The first page supplies the title, sole author, affiliation, correspondence address, ORCID, abstract and keywords. [Graphical_abstract.png](figures/Graphical_abstract.png) is the optional graphical abstract. It illustrates the input-substitution check in GSE18508.
- Provide the [supplementary PDF](supplementary/Supplementary_material.pdf) and the companion `gokit-v0.2.0-supplement.zip`. The ZIP includes the exact source distribution, research code, result records, public data identifiers and hashes, workbook, and figure and article sources. The [reproduction guide](README.md) explains how to retrieve the original data and reproduce the analysis. The server allows supplementary files in any format. A separate deposit is optional.
- Cite the [gokit project](https://github.com/JLSteenwyk/gokit) as the project home. Refer to v0.2.0 and `gokit-0.2.0.tar.gz` for the tested software. A moving branch or an unpinned registry installation may differ. The release is local pending separate approval for public distribution.

## Author review before posting

1. Review the scientific interpretation, references, figures, contribution statement, contact information and final files. The author supplied the byline source and confirmed the funding and company declarations for this work.
2. Check the description of OpenAI Codex use in Methods and Acknowledgments, including the role of AI in development, analysis, visualization and drafting. The [author instructions](https://www.preprints.org/instructions-for-authors) assign responsibility for the article to its human author. Software checks do not replace that review.
3. Confirm the rights to redistribute the material, including the GO attribution and transformed data. The preprint is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) if posted. The software carries its [MIT license](../LICENSE.md). Third-party data retain their respective terms. Posted work and its DOI record cannot be completely removed.
4. Obtain explicit authorization for each public action. Preparing these files gives no permission to push code or tags, publish a release, redistribute files, or submit the preprint.
