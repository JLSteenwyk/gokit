"""Compile one numerical source to reader Markdown, standalone LaTeX, PDF and Word."""

from __future__ import annotations

import argparse
import csv
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from evidence import PAPER, Evidence, require
from figures import draw
from release import SOURCE, SOURCE_HASH, TAG
from review_copy import review

SCRIPTS = PAPER / "scripts"
TEMPLATE = SCRIPTS / "manuscript.md.in"
FIGURES = {
    1: "Two source annotations contribute one hit in the higher-ranked list.",
    2: "Exact conditional probabilities and null discoveries.",
    3: "Measured wall time and peak resident memory by workload, cache and API.",
}


def numeric_text(key, spec, values):
    if key not in values:
        raise KeyError(f"Missing numerical claim {key}")
    if spec == "sci":
        base, exponent = f"{values[key]:.2e}".split("e")
        return "$" + base + r"\times 10^{" + str(int(exponent)) + "}$"
    return format(values[key], spec or "")


def insert_values(data):
    rows = []

    def substitute(match):
        key, spec = match.groups()
        if key in ("table1", "figure1", "figure2", "figure3"):
            return "GOKIT" + key.upper()
        result = numeric_text(key, spec, data.values)
        rows.append([key, data.values[key], result])
        return result

    body = re.sub(r"\{\{(\w+)(?::([^}]+))?\}\}", substitute, TEMPLATE.read_text(encoding="utf-8"))
    for token, value in (
        ("GOKITTAG", TAG),
        ("GOKITSOURCE", SOURCE),
        ("GOKITSHA", SOURCE_HASH[:16]),
    ):
        body = body.replace(token, value)
    require("{{" not in body, "Unresolved manuscript substitution")
    with (PAPER / "results/manuscript_values.tsv").open("w", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(["key", "value", "display"])
        writer.writerows(rows)
    abstract = body.split("## Abstract\n\n")[1].split("\n\n")[0]
    text = "\n".join(
        p
        for p in body.split("## Abstract")[1]
        .split("## Code and data availability")[0]
        .split("\n\n")
        if not p.startswith(("#", "**Fig", "**Table", "GOKIT", "**Keywords"))
    )
    require("@" not in abstract and len(abstract.split()) <= 300, "Abstract limit")
    nwords = len(text.split())
    require(1500 <= nwords <= 2500, "Check body length")
    print(
        f"{nwords} words from abstract through discussion excluding titles, keywords and legends, "
        f"{len(abstract.split())} in the abstract, {len(rows)} interpolated values."
    )
    return body.rstrip() + "\n\n## References\n"


def pandoc(source, fmt, *args):
    command = [
        "pandoc",
        "--from=markdown-implicit_figures",
        "--to=" + fmt,
        "--citeproc",
        "--csl=scripts/numbered.csl",
        "--bibliography=references.bib",
        "--wrap=none",
        "--fail-if-warnings",
        *args,
    ]
    return subprocess.run(
        command, input=source, check=True, cwd=PAPER, text=True, stdout=subprocess.PIPE
    ).stdout


def table_rows():
    with (PAPER / "tables/Table1.tsv").open() as f:
        rows = list(csv.reader(f, delimiter="\t"))
    header = ["Study", "N", "n", "Tests", "Zero", "Over", "Under", "Groups"]
    return [header] + [[r[0]] + [format(int(v), ",") for v in r[1:]] for r in rows[1:]]


def as_markdown(body, word=False):
    rows = table_rows()
    table = ["| " + " | ".join(row) + " |" for row in rows]
    table.insert(
        1, "|:----------------------|------:|----:|------:|------:|-----:|------:|-------:|"
    )
    body = body.replace("GOKITTABLE1", "\n".join(table))
    for num, desc in FIGURES.items():
        layout = "{width=6.25in}" if word else ""
        body = body.replace(f"GOKITFIGURE{num}", f"![{desc}](figures/Fig{num}.png)" + layout)
    return body


def reader_markdown(body):
    md = pandoc(as_markdown(body), "gfm+tex_math_dollars")
    # Replace citeproc's HTML layout wrappers with a portable numbered Markdown list.
    md = re.sub(r"</?(?:div|span)\b[^>]*>", "", md)
    md = re.sub(r"\n{3,}", "\n\n", md)
    md = "\n".join(row.rstrip() for row in md.splitlines()).strip() + "\n"
    require("GOKITFIGURE" not in md and "GOKITTABLE" not in md, "Unresolved figure or table")
    (PAPER / "manuscript.md").write_text(md, encoding="utf-8")


def tex_table():
    header, *rows = table_rows()
    header[1:3] = ["$N$", "$n$"]
    content = "\n".join(" & ".join(row) + r" \\" for row in rows)
    return (
        r"\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lrrrrrrr@{}}"
        + "\n"
        + r"\toprule"
        + "\n"
        + " & ".join(header)
        + r" \\"
        + "\n"
        + r"\midrule"
        + "\n"
        + content
        + "\n"
        + r"\bottomrule"
        + "\n"
        + r"\end{tabular*}"
    )


def typeset(body, offline):
    heading, rest = body.split("\n", 1)
    title = heading.removeprefix("# ")
    tex = pandoc(rest, "latex", "--shift-heading-level-by=-1")
    for num in FIGURES:
        sentinel = f"GOKITFIGURE{num}\n\n"
        start = tex.index(sentinel)
        caption = tex[start + len(sentinel) :].split("\n\n")[0]
        require(caption.startswith(r"\textbf{Fig"), caption[:140])
        figure = (
            r"\begin{figure}[!htbp]"
            + "\n"
            + r"\centering"
            + "\n"
            + r"\includegraphics[width=\linewidth]{figures/Fig"
            + str(num)
            + ".pdf}\n"
            + r"\par\vspace{5pt}\legendtype "
            + caption
            + "\\par\n"
            + r"\end{figure}"
        )
        tex = tex.replace(sentinel + caption, figure)
    before, after = tex.split("GOKITTABLE1")
    caption = before.strip().split("\n\n")[-1]
    note = after.strip().split("\n\n")[0]
    require(caption.startswith(r"\textbf{Table 1."), "Check the title of Table 1")
    table = (
        r"\begin{table}[!htbp]\sffamily\small\color{ink}"
        + "\n"
        + caption
        + r"\par\vspace{3pt}"
        + "\n"
        + tex_table()
        + "\n"
        + r"\par\vspace{3pt}\legendtype "
        + note
        + "\\par\n"
        + r"\end{table}"
    )
    tex = tex.replace(caption + "\n\nGOKITTABLE1\n\n" + note, table)
    for token in (
        "By default, each gene",
        r"\hypertarget{results}",
        r"\begin{table}[!htbp]",
    ):
        if token not in tex:
            raise ValueError(f"Check reader pagination near {token}")
        tex = tex.replace(token, r"\clearpage" + "\n" + token, 1)
    fig3 = tex.rindex(r"\begin{figure}")
    tex = tex[:fig3] + r"\clearpage" + "\n" + tex[fig3:]
    document = (SCRIPTS / "reader.tex.in").read_text().replace("__TITLE__", title)
    document = document.replace("__CONTENT__", tex)
    compile_pdf(document, PAPER / "manuscript.tex", offline)


def compile_pdf(document: str, texfile: Path, offline: bool):
    """Compile a standalone typescript, keeping logs outside the manuscript tree."""
    texfile.write_text(document)
    command = ["tectonic", "--untrusted"]
    if offline:
        command.append("--only-cached")
    with tempfile.TemporaryDirectory() as tmp:
        command.extend(["--keep-logs", "-o", tmp, str(texfile.relative_to(PAPER))])
        process = subprocess.run(
            command, cwd=PAPER, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
        )
        logs = PAPER.parent / "benchmark_results/typesetting"
        logs.mkdir(parents=True, exist_ok=True)
        (logs / f"{texfile.stem}.txt").write_text(process.stdout)
        log = Path(tmp) / (texfile.stem + ".log")
        if log.exists():
            (logs / log.name).write_bytes(log.read_bytes())
        if process.returncode:
            raise RuntimeError(process.stdout[-2400:])
        issues = [
            line
            for line in process.stdout.splitlines()
            if "warning:" in line and "absolute path" not in line
        ]
        if issues:
            print("\n".join(issues[:10]))
        texfile.with_suffix(".pdf").write_bytes((Path(tmp) / (texfile.stem + ".pdf")).read_bytes())


def editable(body):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "preprint.docx"
        pandoc(as_markdown(body, word=True), "docx", "--standalone", "-o", str(path))
        review(path, PAPER / "manuscript.docx")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--text-only", action="store_true", help="reuse figures during revision")
    args = parser.parse_args()
    os.environ["SOURCE_DATE_EPOCH"] = "1798243200"
    data = Evidence().build()
    if not args.text_only:
        draw(data)
    source = insert_values(data)
    reader_markdown(source)
    subprocess.run([sys.executable, SCRIPTS / "verify_references.py"], check=True)
    typeset(source, args.offline)
    editable(source)


if __name__ == "__main__":
    main()
