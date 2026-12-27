"""Check the built manual's local links, section references and offline assets."""

import argparse
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.anchors = set()
        self.links = []
        self.equations = 0
        self.meta = {}
        self.canonical = []
        self.structured = []
        self.in_json = False
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_data(self, data):
        if self.in_json:
            self.structured.append(json.loads(data))

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_json = False

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "meta":
            self.meta[fields.get("property") or fields.get("name")] = fields.get("content")
        if tag == "link" and fields.get("rel") == "canonical":
            self.canonical.append(fields["href"])
        if tag == "script":
            self.in_json = fields.get("type") == "application/ld+json"
        if tag == "math":
            self.equations += 1
        for key in ("id", "name"):
            if fields.get(key):
                self.anchors.add(fields[key])
        for key in ("src", "href", "poster"):
            url = fields.get(key)
            if url:
                # A reader may follow an external citation. Rendering needs local assets.
                rel = (fields.get("rel") or "").lower().split()
                asset = key != "href" or (tag == "link" and "stylesheet" in rel)
                self.links.append((url, asset))


def check_discovery(root, pages):
    base = "https://jlsteenwyk.com/gokit/"
    index = (root / "llms.txt").read_text(encoding="utf-8")
    guide = (root / "llms-full.txt").read_text(encoding="utf-8")
    package = json.loads((root / "software.jsonld").read_text(encoding="utf-8"))
    if pages[root / "index.html"].structured != [package]:
        raise ValueError("Homepage and software.jsonld disagree")
    if f"pip install gokit=={package['softwareVersion']}" not in guide:
        raise ValueError("Manual is missing the versioned install command")
    expected = []
    descriptions = set()
    for path, page in pages.items():
        name = path.relative_to(root).as_posix()
        if name in ("search.html", "genindex.html", "py-modindex.html"):
            if "noindex" not in page.meta.get("robots", ""):
                raise ValueError(f"Missing noindex on {name}")
            continue
        address = (
            base + name.removesuffix("index.html") if path.name == "index.html" else base + name
        )
        expected.append(address)
        if page.canonical != [address] or page.meta.get("og:url") != address:
            raise ValueError(f"Incorrect canonical URL on {name}")
        description = page.meta.get("description")
        if not description or description in descriptions:
            raise ValueError(f"Missing or duplicate description on {name}")
        descriptions.add(description)
        if len(page.structured) != 1 or page.structured[0].get("url") != address:
            raise ValueError(f"Missing or incorrect structured data on {name}")
        if f"]({address})" not in index or f"\n{address}\n" not in guide:
            raise ValueError(f"Missing {name} from text documentation")
    locations = ET.parse(root / "sitemap.xml").findall(".//{*}loc")
    if sorted(loc.text for loc in locations) != sorted(expected):
        raise ValueError("Sitemap differs from the canonical documentation pages")


def check_site(root):
    root = root.resolve()
    pages = {path: Page(path) for path in root.rglob("*.html")}
    methods = root / "methods.html"
    if root / "index.html" not in pages or methods not in pages or not pages[methods].equations:
        raise ValueError("Expected an index and a methods page with native MathML")
    check_discovery(root, pages)
    issues = []
    count = 0
    for source, page in pages.items():
        for url, asset in page.links:
            target = urlsplit(url)
            if target.scheme or target.netloc:
                if asset and target.scheme != "data":
                    issues.append(f"{source.relative_to(root)} loads an external asset {url}")
                continue
            count += 1
            dest = (source.parent / unquote(target.path)).resolve() if target.path else source
            if dest.is_dir():
                dest = dest / "index.html"
            fragment = unquote(target.fragment)
            if (
                not dest.is_relative_to(root)
                or not dest.is_file()
                or (dest in pages and fragment and fragment not in pages[dest].anchors)
            ):
                issues.append(f"{source.relative_to(root)} has an invalid link {url}")
    if issues:
        raise ValueError("\n".join(issues))
    print(f"Verified {len(pages)} HTML pages, {count} local links and offline HTML assets.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    check_site(parser.parse_args().site)
