"""Style a compact, editable preprint with native tables, equations and page numbers."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
RELS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
W = "{" + NS + "}"
R = "{" + RELS + "}"
for key, value in {
    "w": NS,
    "r": RELS,
    "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
}.items():
    ET.register_namespace(key, value)


def child(parent, tag, **attrs):
    element = parent.find(W + tag)
    if element is None:
        element = ET.SubElement(parent, W + tag)
    for key, val in attrs.items():
        element.set(W + key, str(val))
    return element


def options(p):
    props = p.find(W + "pPr")
    if props is None:
        props = ET.Element(W + "pPr")
        p.insert(0, props)
    return props


def style_paragraph(p):
    props = options(p)
    style = props.find(W + "pStyle")
    label = style.get(W + "val", "") if style is not None else ""
    content = "".join(t.text or "" for t in p.iter(W + "t")).strip()
    figure = p.find(".//" + W + "drawing") is not None
    header = label.startswith("Heading")
    caption = content.startswith(("Fig ", "Table 1."))
    table = label == "Compact"
    bibliography = label == "Bibliography"
    if figure or header or content.startswith("Table 1."):
        child(props, "keepNext")
    if header or caption or bibliography:
        child(props, "keepLines")
    if figure:
        child(props, "jc", val="center")
    if bibliography:
        child(props, "ind", left=430, hanging=430)
    child(
        props,
        "spacing",
        line=240 if (table or figure or caption or bibliography) else 258,
        lineRule="auto",
        before=80 if header else 0,
        after=32 if table else 62 if bibliography else 84,
    )
    for run in p.iter(W + "r"):
        fmt = run.find(W + "rPr")
        if fmt is None:
            fmt = ET.Element(W + "rPr")
            run.insert(0, fmt)
        if header:
            child(fmt, "b")
            child(fmt, "color", val="00204D")
            child(fmt, "sz", val={"Heading1": 34, "Heading2": 28, "Heading3": 24}.get(label, 24))
        elif table or caption or bibliography:
            child(fmt, "sz", val=19 if table else 20)
        elif fmt.find(W + "rStyle") is None:
            child(fmt, "sz", val=22)


def as_xml(element):
    return ET.tostring(element, encoding="utf-8", xml_declaration=True)


def review(source: Path, dest: Path):
    with ZipFile(source) as f:
        parts = {path: f.read(path) for path in f.namelist()}
    document = ET.fromstring(parts["word/document.xml"])
    metadata = ET.fromstring(parts["docProps/core.xml"])
    heading = next(document.iter(W + "p"))
    title = "".join(t.text or "" for t in heading.iter(W + "t")).strip()
    for key, value in (("creator", "Jacob L. Steenwyk"), ("title", title)):
        tag = "{http://purl.org/dc/elements/1.1/}" + key
        element = metadata.find(tag)
        if element is None:
            element = ET.SubElement(metadata, tag)
        element.text = value
    parts["docProps/core.xml"] = as_xml(metadata)
    section = document.find(".//" + W + "sectPr")
    if section is None:
        raise ValueError("Missing page settings in Pandoc document")
    footer_id = "rIdGokitPages"
    child(section, "footerReference", type="default").set(R + "id", footer_id)
    child(section, "pgSz", w=12240, h=15840)
    child(
        section,
        "pgMar",
        left=1260,
        right=1260,
        top=1170,
        bottom=1170,
        header=620,
        footer=620,
        gutter=0,
    )
    for p in document.iter(W + "p"):
        style_paragraph(p)
    for row in document.iter(W + "tr"):
        child(child(row, "trPr"), "cantSplit")
    # Keep all native cells for readers with screen readers or table edits.
    for table in document.iter(W + "tbl"):
        for row in table.findall(W + "tr")[:-1]:
            for p in row.iter(W + "p"):
                child(options(p), "keepNext")
    parts["word/document.xml"] = as_xml(document)
    footer = ET.Element(W + "ftr")
    line = child(footer, "p")
    child(child(line, "pPr"), "jc", val="right")
    run = child(line, "r")
    child(child(run, "rPr"), "sz", val=18)
    child(run, "t").text = "Preprint   /   Not peer reviewed   /   gokit v0.2.0   /   "
    child(run, "t").set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    field = child(line, "fldSimple", instr="PAGE")
    child(child(field, "r"), "t").text = "1"
    parts["word/footer1.xml"] = as_xml(footer)
    rel = "word/_rels/document.xml.rels"
    parts[rel] = parts[rel].replace(
        b"</Relationships>",
        (
            f'<Relationship Id="{footer_id}" Type="{RELS}/footer" Target="footer1.xml"/>'
            "</Relationships>"
        ).encode(),
    )
    types = "[Content_Types].xml"
    parts[types] = parts[types].replace(
        b"</Types>",
        b'<Override PartName="/word/footer1.xml" ContentType="application/'
        b'vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>',
    )
    if b"footer1.xml" not in parts[rel] or b"footer1.xml" not in parts[types]:
        raise ValueError("Page numbering link missing")
    with ZipFile(dest, "w") as f:
        for name, data in sorted(parts.items()):
            if name.endswith((".xml", ".rels")):
                ET.fromstring(data)
            f.writestr(ZipInfo(name, (2026, 12, 26, 0, 0, 0)), data, compress_type=ZIP_DEFLATED)
