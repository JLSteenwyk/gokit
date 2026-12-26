"""Page descriptions, canonical addresses, structured data, sitemap and llms.txt."""

import json
from pathlib import Path
from xml.etree import ElementTree as ET

NAME = "gokit"
BASE = "https://jlsteenwyk.com/gokit/"
REPO = "https://github.com/JLSteenwyk/gokit"
IMAGE = "_static/img/figures/tutorial_heatmap.png"
IMAGE_ALT = "gokit plot summarizing enriched and depleted Gene Ontology terms across studies"
SOFTWARE = {
    "programmingLanguage": "Python",
    "runtimePlatform": "Python 3.10 or newer",
    "license": "https://github.com/JLSteenwyk/gokit/blob/main/LICENSE.md",
    "downloadUrl": "https://pypi.org/project/gokit/",
}
RESOURCES = [
    ("Source code", "https://github.com/JLSteenwyk/gokit"),
    ("Python package", "https://pypi.org/project/gokit/"),
]
# Page name: (title, description). Update an entry when its page changes.
PAGES = {
    "index": (
        "gokit — Gene Ontology enrichment on the command line",
        "gokit is a command-line toolkit for Gene Ontology (GO) enrichment analysis. Test gene lists, compare studies and replay evidence for a selected term.",
    ),
    "tutorial": ("Offline enrichment tutorial", "Reproduce a result from 40 synthetic genes."),
    "methods": ("Statistical and semantic methods", "Explore the sampling frame, Fisher alternatives, adjustment and term comparisons."),
    "api": ("Python API", "Prepare a population and test multiple study lists in Python."),
    "migration": ("Migration from 0.1", "Understand changes to inference, annotation and output."),
    "advanced/index": (
        "GO enrichment options, input formats and plots — gokit",
        "Run single or batch GO enrichment with Fisher's exact test, compare studies by semantic similarity, validate inputs, make plots and look up options.",
    ),
    "frequently_asked_questions/index": (
        "Gene Ontology enrichment FAQ — gokit",
        "Which test does gokit use, which association files can it read and which multiple testing corrections does it offer? Find answers and install help.",
    ),
    "about/index": (
        "About gokit — GO enrichment and semantic similarity",
        "Learn what gokit covers, from overrepresentation analysis and semantic similarity to plots and GAF, GPAD, id2gos and gene2go files.",
    ),
    "change_log/index": (
        "gokit release notes",
        "Track changes to gokit enrichment analysis, multiple testing correction, association file formats, semantic similarity and plotting.",
    ),
    "other_software/index": (
        "Related genomics tools — gokit",
        "Find tools that produce or build on gene sets, including OrthoHMM for orthogroups, ClustKIT for protein clusters and PhyKIT for evolutionary analysis.",
    ),
}

def url(name):
    """Return the public address of a page, without index.html."""
    if name == "index" or name.endswith("/index"):
        return BASE + name.removesuffix("index")
    return BASE + name + ".html"


def software():
    data = {
        "@context": "https://schema.org",
        "@type": ["SoftwareApplication", "SoftwareSourceCode"],
        "@id": BASE + "#software",
        "name": NAME,
        "url": BASE,
        "description": PAGES["index"][1],
        "applicationCategory": "ScienceApplication",
        "codeRepository": REPO,
        "isAccessibleForFree": True,
        "maintainer": {
            "@type": "Person",
            "@id": "https://jlsteenwyk.com/#person",
            "name": "Jacob L. Steenwyk",
            "url": "https://jlsteenwyk.com/",
        },
    }
    data.update(SOFTWARE)
    if IMAGE:
        data["image"] = BASE + IMAGE
    return data


def page_context(app, name, template, context, doctree):
    if name not in app.env.found_docs:
        return
    fallback = f"{context.get('title', NAME)} — {NAME}"
    heading, description = PAGES.get(name, (fallback, ""))
    data = software()
    if name != "index":
        data = {
            "@context": "https://schema.org",
            "@type": "TechArticle",
            "headline": heading,
            "description": description,
            "url": url(name),
            "inLanguage": "en",
            "about": {"@id": data["@id"], "name": NAME, "url": BASE},
            "isPartOf": {"@type": "WebSite", "name": NAME + " documentation", "url": BASE},
        }
    context.update(
        pageurl=url(name), heading=heading, summary=description, structured=data,
        social_image=BASE + IMAGE if IMAGE else "", social_image_alt=IMAGE_ALT,
    )


def write_indexes(app, exception):
    if exception or app.builder.name != "html":
        return
    out = Path(app.outdir)
    # The custom domain belongs to the main website. Sphinx would claim it here.
    (out / "CNAME").unlink(missing_ok=True)
    names = [name for name in PAGES if name in app.env.found_docs]
    names += sorted(app.env.found_docs - PAGES.keys())
    root = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    lines = [f"# {NAME}", "", "> " + PAGES["index"][1], "", "## Documentation", ""]
    for name in names:
        ET.SubElement(ET.SubElement(root, "url"), "loc").text = url(name)
        title, description = PAGES.get(name, (name, ""))
        lines.append(f"- [{title}]({url(name)})" + (f": {description}" if description else ""))
    lines += ["", "## Software and citation", ""]
    lines += [f"- [{label}]({link})" for label, link in RESOURCES]
    lines.append(f"- [Software metadata]({BASE}software.jsonld)")
    ET.ElementTree(root).write(out / "sitemap.xml", encoding="utf-8", xml_declaration=True)
    (out / "llms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "software.jsonld").write_text(json.dumps(software(), indent=2) + "\n", encoding="utf-8")


def setup(app):
    app.connect("html-page-context", page_context)
    app.connect("build-finished", write_indexes)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
