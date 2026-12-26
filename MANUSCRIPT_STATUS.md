# Manuscript status

Working question: can an analyst reproduce each reported count, probability and adjustment from a batch run? The manuscript will use measured results and a worked public example. Authorship, affiliations, disclosures, journal submission and public release are for the maintainer.

The study design and sources are fixed in `benchmarks/PROTOCOL.md` and `benchmarks/DATA.md`. Show the five-study comparison and edge-sensitivity results, including the obsolete yeast assignment, differences in fly annotation coverage and lack of orthology inference. Use the explicit selected-tail counterexample, GOATOOLS reproducibility statistics and an actual replay. Simulation, unprofiled runtime and replay evidence are saved in `benchmarks/results`.

Both named OUP journals prohibit prompt-drafted papers. Prepare a research draft with explicit disclosure for the methods/software criteria of PLOS ONE. Require the researchers to establish authorship, check contributions, validate results, review and revise the text and authorize any public archival steps separately. See the forthcoming venue memo. Include a focused integrity test as evidence for practical utility.

The 36-item bibliography and citation register now include 33 DOI records, 18 matching MEDLINE records and original source checks for non-DOI items. See `paper/REFERENCE_AUDIT.md` and `paper/VENUE.md`. Final citation usage will be checked against the rendered Markdown.

The saved witness table and per-observation ledgers now drive `paper/scripts/evidence.py`, which exports the main table, seven supplemental tables and a traceable claims file under `paper/results/`. Use `FBgn0010097` to illustrate duplicate ancestry on the higher fly list.

Three figures now cover the path and biological example, the statistical diagnostic and simulations, and timing with peak RSS. Checked rendered PDFs, embedded Arial fonts, RGB TIFF sizes and 600 dpi resolution. The script enforces full inclusion of timing replicates.

The first full research draft is available in `paper/manuscript.pdf` and `paper/manuscript.docx`. Its [supporting methods](paper/supplementary/README.md) accompany all seven supplemental tables. Human review and public archival are pending. A clean run matched 18 scientific files after the semantic reference correction. Repeat the complete driver after final scientific and technical review.

Added the validated clustering option to the implementation and supplemental comparison. Rebuild the rendered documents after final checks. The reproduction driver now compares 19 generated files.
