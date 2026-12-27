"""Cross-check reader and editable files against the figure and table sources."""

from __future__ import annotations

import csv
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

from PIL import Image
from release import PIN, SOURCE_HASH

PAPER = Path(__file__).resolve().parents[1]
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def verify_text(content):
    content = " ".join(content.split())
    check("For author confirmation" not in content, "Remove resolved editorial notes")
    for token in (
        "Jacob L. Steenwyk",
        "jlsteenwyk@gmail.com",
        "0000-0002-8436-595X",
        "Independent Researcher",
        "Keywords",
        "Abstract",
        "v0.2.0",
        "gokit-0.2.0.tar.gz",
        "Competing interests",
        "Serova Bio, Inc.",
        "SPARKIT Science Inc.",
        "ForensisGroup Inc.",
        "specific grant",
        "These companies did not participate",
        "Author contributions",
        "Funding",
        "Acknowledgments",
    ):
        check(token in content, "Missing " + token)
    check(
        not re.search(r"GOKIT[A-Z]+|\{\{|\ufffd|0\.2\.0\.dev|Research draft", content),
        "Unrendered text or obsolete version",
    )


def editable(pngs):
    with ZipFile(PAPER / "manuscript.docx") as file:
        check(file.testzip() is None, "Damaged Word archive")
        doc = ET.fromstring(file.read("word/document.xml"))
        footer = ET.fromstring(file.read("word/footer1.xml"))
        images = [file.read(n) for n in file.namelist() if n.startswith("word/media/")]
    check(sorted(images) == sorted(pngs), "Word images differ from generated PNGs")
    check(len(list(doc.iter(W + "drawing"))) == len(pngs), "Missing Word drawing")
    check(doc.find(".//" + M + "oMath") is not None, "Native equations missing")
    content = "".join(t.text or "" for t in doc.iter(W + "t"))
    verify_text(content)
    page = footer.find(".//" + W + "fldSimple")
    check(page is not None and page.get(W + "instr") == "PAGE", "Missing page number")
    tables = list(doc.iter(W + "tbl"))
    check(len(tables) == 1, "Expected a single editable table")
    rows = [
        ["".join(t.text or "" for t in cell.iter(W + "t")) for cell in row.iter(W + "tc")]
        for row in tables[0].iter(W + "tr")
    ]
    with (PAPER / "tables/Table1.tsv").open() as f:
        records = list(csv.reader(f, delimiter="\t"))[1:]
    formatted = [[name, *(f"{int(v):,}" for v in counts)] for name, *counts in records]
    check(rows[1:] == formatted, "Word table differs from Table1.tsv")
    print(f"Word verified {len(records)} data rows, native equations and {len(images)} images.")


def pdf(path):
    check(path.read_bytes().startswith(b"%PDF-"), f"Invalid PDF: {path}")
    if shutil.which("pdffonts"):
        records = subprocess.check_output(["pdffonts", path], text=True).splitlines()[2:]
        check(
            records and all(r.split()[-5] == "yes" for r in records),
            f"Unembedded font in {path.name}",
        )


def main():
    pdf(PAPER / "manuscript.pdf")
    supplement = PAPER / "supplementary/Supplementary_material.pdf"
    pdf(supplement)
    if shutil.which("pdftotext"):
        text = subprocess.check_output(
            ["pdftotext", "-layout", PAPER / "manuscript.pdf", "-"], text=True
        )
        verify_text(text)
        appendix = subprocess.check_output(["pdftotext", "-layout", supplement, "-"], text=True)
        for item in ("1", "2", "3", "4", "5", "5b", "6", "7", "8"):
            check("Table S" + item + "." in appendix, "Missing supplementary table S" + item)
        for item in (PIN["package_revision"], SOURCE_HASH):
            check(item in appendix, "Missing software identifier " + item)
        check(len(appendix.rstrip().split("\f")) == 7, "Check supplementary pagination")
        for token in (
            "Jacob L. Steenwyk",
            "0000-0002-8436-595X",
            "jlsteenwyk@gmail.com",
            "Independent Researcher",
            "Keywords",
            "Abstract",
            "v0.2.0",
        ):
            check(token in text.split("\f")[0], f"First page lacks {token}")
        for heading in ("Abstract", "Table 1.", "Fig 1.", "Fig 2.", "Fig 3.", "References"):
            check(heading in text, f"Expected {heading} in the reader PDF")
    pngs = []
    for n in range(1, 4):
        base = PAPER / f"figures/Fig{n}"
        pdf(base.with_suffix(".pdf"))
        svg = ET.parse(base.with_suffix(".svg"))
        check(svg.findall(".//{http://www.w3.org/2000/svg}text"), "Missing SVG text")
        png = base.with_suffix(".png")
        pngs.append(png.read_bytes())
        with Image.open(png) as img:
            check(img.width >= 6.9 * 300, "Insufficient PNG resolution")
            img.verify()
        with Image.open(base.with_suffix(".tif")) as img:
            check(img.info["compression"] == "tiff_lzw" and img.mode == "RGB", "TIFF format")
            check(min(img.info["dpi"]) == 600 and img.width == 4140, "TIFF resolution")
            img.load()
    editable(pngs)
    base = PAPER / "figures/Graphical_abstract"
    pdf(base.with_suffix(".pdf"))
    svg = ET.parse(base.with_suffix(".svg"))
    check("21,104" in "".join(svg.getroot().itertext()), "Graphical abstract lacks verified count")
    with Image.open(base.with_suffix(".png")) as img:
        check(img.width == 3200 and img.height == 1860, "Graphical abstract dimensions")
        img.verify()
    print("Verified preprint PDF, graphical abstract and all 3 figure sets.")


if __name__ == "__main__":
    main()
