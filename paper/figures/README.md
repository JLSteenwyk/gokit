# Figure files

Each numbered figure is rendered at 6.9 inches wide. The reader PDF uses the vector PDFs. The SVGs preserve live text. The PNGs are 320 dpi previews suitable for the editable manuscript. The RGB TIFFs use lossless LZW compression at 600 dpi. Arial is available on the study machine and embedded in the PDFs. The renderer falls back to DejaVu Sans for inspection on other systems. The separate graphical abstract is an 8 × 4.65 inch PNG at 400 dpi, with PDF and editable SVG versions.

| File | Inputs in `benchmarks/results/` | Checks |
|---|---|---|
| [Graphical abstract](Graphical_abstract.png) | `traceability.json`, `public.tsv.gz` | The two 250-gene grids use the observed replacement IDs, original and edited study hashes, common results hash and 21,104 rows. |
| Fig1 | `paths.tsv`, `traceability.json`, `public.tsv.gz` | Two source associations for FBgn0010097, one counted gene. Verify the fold denominator, direction and adjusted cutoff. |
| Fig2 | `simulation.json`, `simulation.tsv.gz` | Independently enumerate 12-gene margins and recalculate global null counts and Wilson intervals. |
| Fig3 | `performance.tsv` and `performance.json` | Check result hashes, re-estimate every median and quartile, and include every measured run within the plot limits. |

See the manuscript for legends, source citations and disclosure. Run `python paper/scripts/figures.py` to rebuild the figures and tables. The script uses Matplotlib, the simple pypubfigs theme and the contrast, cividis and Wong palettes. Shapes, labels, line types and open symbols provide additional encodings.
