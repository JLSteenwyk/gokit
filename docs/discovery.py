"""Page descriptions, canonical addresses, structured data, sitemap and llms.txt."""

import json
from pathlib import Path
from urllib.parse import urljoin
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from docutils import nodes

NAME = "gokit"
BASE = "https://jlsteenwyk.com/gokit/"
REPO = "https://github.com/JLSteenwyk/gokit"
IMAGE = "_static/img/figures/tutorial_heatmap.png"
IMAGE_ALT = "gokit plot summarizing enriched and depleted Gene Ontology terms across studies"
AUTHOR = {
    "@type": "Person",
    "name": "Jacob L. Steenwyk",
    "url": "https://jlsteenwyk.com/",
    "sameAs": "https://orcid.org/0000-0002-8436-595X",
}
# Page name: (title, description). Update an entry when its page changes.
PAGES = {
    "index": (
        "gokit — Gene Ontology enrichment on the command line",
        "gokit is a command-line toolkit for Gene Ontology (GO) enrichment analysis. Test "
        "gene lists, compare studies and replay evidence for a selected term.",
    ),
    "tutorial": (
        "GO enrichment tutorial with example files — gokit",
        "Run a GO enrichment analysis on 40 synthetic genes, check fold enrichment, "
        "compare studies and trace one result back to its annotations.",
    ),
    "methods": (
        "GO enrichment statistics and semantic similarity — gokit",
        "Learn how gokit defines the background, applies Fisher’s exact test, adjusts for "
        "multiple testing and compares GO terms across studies.",
    ),
    "api": (
        "Python API for Gene Ontology enrichment — gokit",
        "Prepare a reference population once, test multiple gene lists and inspect "
        "enrichment results from Python with the gokit API.",
    ),
    "migration": (
        "Upgrading from gokit 0.1 to 0.2",
        "Review changes to Fisher’s exact test, annotation handling and output files "
        "before comparing results with gokit 0.1.",
    ),
    "citation": (
        "How to cite gokit — software, methods and data",
        "Cite the gokit release, find the methods preprint and supporting data, and record "
        "the inputs and settings needed to reproduce a GO analysis.",
    ),
    "advanced/index": (
        "GO enrichment options, input formats and plots — gokit",
        "Run single or batch GO enrichment with Fisher's exact test, compare studies by "
        "semantic similarity, validate inputs, make plots and look up options.",
    ),
    "frequently_asked_questions/index": (
        "Gene Ontology enrichment FAQ — gokit",
        "Choose a background population for GO enrichment, check annotation coverage, "
        "interpret zero hits and troubleshoot differences between tools.",
    ),
    "about/index": (
        "About gokit — GO enrichment and semantic similarity",
        "Learn what gokit covers, from overrepresentation analysis and semantic similarity "
        "to plots and GAF, GPAD, id2gos and gene2go files.",
    ),
    "change_log/index": (
        "gokit release notes",
        "Track changes to gokit enrichment analysis, multiple testing correction, "
        "association file formats, semantic similarity and plotting.",
    ),
    "other_software/index": (
        "Related genomics tools — gokit",
        "Find tools that produce or build on gene sets, including OrthoHMM for "
        "orthogroups, ClustKIT for protein clusters and PhyKIT for evolutionary analysis.",
    ),
}


def url(name):
    """Return the public address of a page, without index.html."""
    if name == "index" or name.endswith("/index"):
        return BASE + name.removesuffix("index")
    return BASE + name + ".html"


def software(version):
    return {
        "@context": "https://schema.org",
        "@type": ["SoftwareApplication", "SoftwareSourceCode"],
        "@id": BASE + "#software",
        "name": NAME,
        "url": BASE,
        "description": PAGES["index"][1],
        "applicationCategory": "ScienceApplication",
        "codeRepository": REPO,
        "isAccessibleForFree": True,
        "author": AUTHOR,
        "maintainer": AUTHOR,
        "image": BASE + IMAGE,
        "programmingLanguage": "Python",
        "runtimePlatform": "Python 3.10 or newer",
        "softwareVersion": version,
        "license": f"{REPO}/blob/v{version}/LICENSE.md",
        "downloadUrl": f"https://pypi.org/project/gokit/{version}/",
        "releaseNotes": url("change_log/index"),
        "citation": f"{REPO}/blob/v{version}/paper/manuscript.pdf",
        "sameAs": [REPO, "https://pypi.org/project/gokit/"],
    }


def questions(doctree):
    for section in doctree.findall(nodes.section):
        title = section[0].astext()
        if title.endswith("?"):
            answer = " ".join(
                child.astext() for child in section if isinstance(child, nodes.paragraph)
            )
            yield {
                "@type": "Question",
                "name": title,
                "acceptedAnswer": {"@type": "Answer", "text": answer},
            }


def page_context(app, name, template, context, doctree):
    if name not in app.env.found_docs:
        return
    fallback = f"{context.get('title', NAME)} — {NAME}"
    heading, description = PAGES.get(name, (fallback, ""))
    data = software(app.config.release)
    if name != "index":
        data = {
            "@context": "https://schema.org",
            "@type": "TechArticle",
            "headline": heading,
            "author": AUTHOR,
            "image": BASE + IMAGE,
            "description": description,
            "url": url(name),
            "inLanguage": "en",
            "about": {"@id": data["@id"], "name": NAME, "url": BASE},
            "isPartOf": {"@type": "WebSite", "name": NAME + " documentation", "url": BASE},
        }
    if name == "frequently_asked_questions/index":
        data.update({"@type": "FAQPage", "mainEntity": list(questions(doctree))})
    context.update(
        pageurl=url(name),
        heading=heading,
        summary=description,
        structured=data,
        social_image=BASE + IMAGE if IMAGE else "",
        social_image_alt=IMAGE_ALT,
    )


def guide_text(node):
    """Keep code, equations and table rows intact without navigation or HTML."""
    if isinstance(node, (nodes.raw, nodes.comment)) or "toctree-wrapper" in node.get("classes", []):
        return
    if isinstance(node, nodes.literal_block):
        yield "```" + node.get("language", "") + "\n" + node.astext() + "\n```"
    elif isinstance(node, nodes.row):
        yield " | ".join(cell.astext() for cell in node)
    elif isinstance(node, nodes.title):
        yield "## " + node.astext()
    elif isinstance(node, (nodes.TextElement, nodes.math_block)):
        if node.astext().strip():
            yield node.astext()
    else:
        for child in node:
            if isinstance(child, nodes.Element):
                yield from guide_text(child)


def write_indexes(app, exception):
    if exception or app.builder.name != "html":
        return
    out = Path(app.outdir)
    # The custom domain belongs to the main website. Sphinx would claim it here.
    (out / "CNAME").unlink(missing_ok=True)
    example = Path(app.srcdir).parent / "examples/mini"
    with ZipFile(out / "gokit-example.zip", "w") as archive:
        for filename in (
            "README.md",
            "run.sh",
            "population.txt",
            "positive.tsv",
            "toy.obo",
            "studies.tsv",
            "a.txt",
            "b.txt",
            "mixed.txt",
        ):
            info = ZipInfo("examples/mini/" + filename)
            info.external_attr = (0o100755 if filename == "run.sh" else 0o100644) << 16
            archive.writestr(info, (example / filename).read_bytes(), compress_type=ZIP_DEFLATED)
    names = [name for name in PAGES if name in app.env.found_docs]
    names += sorted(app.env.found_docs - PAGES.keys())
    root = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    package = software(app.config.release)
    lines = [
        f"# {NAME} {app.config.release}",
        "",
        "> " + PAGES["index"][1],
        "",
        f"Install with `python -m pip install gokit=={app.config.release}` (Python 3.10+).",
        "For enrichment, provide a study gene list, its eligible background population, "
        "gene-to-GO associations and an OBO ontology.",
        "",
        "## Documentation",
        "",
    ]
    guide = [lines[0]]
    for name in names:
        ET.SubElement(ET.SubElement(root, "url"), "loc").text = url(name)
        title, description = PAGES.get(name, (name, ""))
        lines.append(f"- [{title}]({url(name)})" + (f": {description}" if description else ""))
        guide.append(url(name))
        tree = app.env.get_and_resolve_doctree(name, app.builder)
        for ref in tree.findall(nodes.reference):
            href = ref.get("refuri")
            if href and ref.astext() != href:
                ref += nodes.Text(f" ({urljoin(url(name), href)})")
        guide.extend(guide_text(tree))
    lines += ["", "## Software and citation", ""]
    lines.append(f"- [Source release]({REPO}/releases/tag/v{app.config.release})")
    lines.append(f"- [Python package]({package['downloadUrl']})")
    lines.append(f"- [Full documentation in plain text]({BASE}llms-full.txt)")
    (out / "llms-full.txt").write_text("\n\n".join(guide) + "\n", encoding="utf-8")
    lines.append(f"- [Software metadata]({BASE}software.jsonld)")
    ET.ElementTree(root).write(out / "sitemap.xml", encoding="utf-8", xml_declaration=True)
    (out / "llms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "software.jsonld").write_text(json.dumps(package, indent=2) + "\n", encoding="utf-8")


def setup(app):
    app.connect("html-page-context", page_context)
    app.connect("build-finished", write_indexes)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
