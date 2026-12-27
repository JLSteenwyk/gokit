"""Assemble a local release-specific preprint from committed files without uploading it."""

from __future__ import annotations

import argparse
import hashlib
import io
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from release import PIN, ROOT, SOURCE, SOURCE_HASH, TAG, check, verify_sources, verify_tag

BASENAME = f"gokit-{TAG}"
SUPPLEMENT = BASENAME + "-supplement.zip"
LATEX = BASENAME + "-LaTeX.zip"
COPIES = {
    "Preprint.pdf": "paper/manuscript.pdf",
    "Manuscript.docx": "paper/manuscript.docx",
    "Graphical_abstract.png": "paper/figures/Graphical_abstract.png",
    "Supplementary_material.pdf": "paper/supplementary/Supplementary_material.pdf",
    "extras/gokit-tables.xlsx": "paper/tables/gokit-tables.xlsx",
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def contents(files):
    return "".join(
        f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in sorted(files.items())
    ).encode()


def archive(files, executable=()):
    """Use stable metadata. Exclude any filesystem entries outside the explicit manifest."""
    out = io.BytesIO()
    with ZipFile(out, "w") as z:
        for name, data in sorted(files.items()):
            info = ZipInfo(name, (2026, 12, 26, 0, 0, 0))
            info.create_system = 3
            info.compress_type = ZIP_DEFLATED
            info.external_attr = (0o100755 if name in executable else 0o100644) << 16
            z.writestr(info, data)
    with ZipFile(out) as z:
        if z.testzip() or z.namelist() != sorted(files):
            raise ValueError("Damaged preprint package")
        for name, data in files.items():
            if z.read(name) != data:
                raise ValueError(f"Changed data in {name}")
    return out.getvalue()


def read_tree(revision):
    """Read a Git snapshot, omitting the upstream's historical generated HTML."""
    tree = git("archive", "--format=zip", revision, "--", ".", ":(exclude)docs/_build")
    with ZipFile(io.BytesIO(tree)) as z:
        files = {f: z.read(f) for f in z.namelist() if not f.endswith("/")}
        executable = {"gokit/" + n for n in files if (z.getinfo(n).external_attr >> 16) & 0o111}
    for path, expected in PIN["source_files"].items():
        if hashlib.sha256(files[path]).hexdigest() != expected:
            raise ValueError(f"Archive source changed at {path}")
    for line in files["paper/results/rebuilt_files.sha256"].decode().splitlines():
        digest, name = line.split("  ", 1)
        if hashlib.sha256(files[name]).hexdigest() != digest:
            raise ValueError(f"Rebuild digest mismatch at {name}")
    return files, executable


def build(dist: Path, revision: str):
    source, executable = read_tree(revision)
    software = {}
    for name, digest in PIN["distributions"].items():
        check(dist / name, digest)
        software["software/" + name] = (dist / name).read_bytes()
    appendix = {"gokit/" + name: data for name, data in source.items()}
    appendix.update(software)
    appendix["README.md"] = f"""# Supplementary files for gokit {TAG}

Read [the article](gokit/paper/manuscript.pdf) and
[the supplementary methods](gokit/paper/supplementary/Supplementary_material.pdf).
The [workbook](gokit/paper/tables/gokit-tables.xlsx) collects ten tables.
[The figure guide](gokit/paper/figures/README.md) links each graphic to its data.

## Software identity

- The software is gokit {TAG} under the [MIT license](gokit/LICENSE.md).
- The source distribution is [software/{SOURCE}](software/{SOURCE}).
- Its SHA-256 is `{SOURCE_HASH}`.
- The software was built at commit `{PIN["package_revision"]}`.
- The accompanying research tree is commit `{revision}`, excluding historical HTML.
  All software inputs match the build commit. See the [record](gokit/paper/results/release.json).

## Reproduce the analysis

Use the [environment and installation instructions](gokit/paper/README.md).
From the extracted directory, with a fresh Python 3.10 environment, R, Pandoc and Tectonic,
run the following. Source archives and TeX resources are downloaded on first use.

```bash
cd gokit
python -m pip install -r benchmarks/requirements.txt ../software/{SOURCE}
python paper/scripts/release.py --installed --dist ../software
python paper/scripts/reproduce.py
```

The [input inventory](gokit/benchmarks/DATA.md) describes source attribution, licenses and
transformations. The [empirical records](gokit/benchmarks/results/) include the original
timings. Regeneration of scientific results works without Git. Only optional remeasurement
of the historical implementation requires Git history. Older software versions appear in
historical review and benchmark records.

To check archive integrity on Linux, run `sha256sum -c SHA256SUMS` in the extracted
directory before rebuilding. Keep the original files if editing the paper directly.
""".encode()
    appendix["SHA256SUMS"] = contents(appendix)
    tex = {
        name: source["paper/" + name]
        for name in [
            "manuscript.tex",
            "references.bib",
            *(f"figures/Fig{n}.pdf" for n in (1, 2, 3)),
        ]
    }
    final = {dest: source[name] for dest, name in COPIES.items()}
    final[SUPPLEMENT] = archive(appendix, executable)
    final["extras/" + LATEX] = archive(tex)
    final.update(software)
    final["README.md"] = f"""# gokit {TAG} preprint

The [PDF](Preprint.pdf) is the reading copy. The [Word file](Manuscript.docx) is editable.
An alternative [LaTeX package](extras/{LATEX}) includes the three vector figures and BibTeX
source. Compile `manuscript.tex` with Tectonic. Its bibliography is already formatted.

## Files for a Preprints.org technical note

1. [Manuscript.docx](Manuscript.docx) contains the article, figures, table and references.
2. [Graphical_abstract.png](Graphical_abstract.png) shows the observed gene substitution.
3. [Supplementary_material.pdf](Supplementary_material.pdf) contains the extended methods
   and compact versions of all nine supporting tables.
4. [{SUPPLEMENT}]({SUPPLEMENT}) supplies the versioned software, data records, sources,
   scripts, figure files and tabular data. It contains the source distribution cited in the paper.

The [workbook](extras/gokit-tables.xlsx) and the two [software distributions](software/)
are also available separately for inspection. They are included in the supplementary ZIP.
The Git tag is `{TAG}` and the local preprint revision is `{revision}`.
The article describes code built at `{PIN["package_revision"]}`.
All 50 software input files agree between revisions.

## Review

Check the final text, figures, scientific interpretation, authorship and AI-use disclosure
before posting. The study-specific funding and company declarations have been confirmed.
This is a local package. Any submission, release publication, upload or push needs explicit
permission. Consult the [author instructions](https://www.preprints.org/instructions-for-authors)
before using the service. The publication plan is preprint only.

The `SHA256SUMS` file covers the individual files in this directory.
""".encode()
    final["SHA256SUMS"] = contents(final)
    return final


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path, help="a new local directory")
    args = parser.parse_args()
    verify_sources()
    verify_tag()
    revision = git("rev-parse", TAG + "^{commit}").decode().strip()
    files = build(args.dist, revision)
    args.out.mkdir(parents=True, exist_ok=False)
    for name, data in files.items():
        path = args.out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    print(f"Assembled {len(files)} files at {args.out} for {TAG} ({revision}).")


if __name__ == "__main__":
    main()
