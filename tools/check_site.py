"""Check the built manual's local links, section references and offline assets."""

import argparse
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.anchors = set()
        self.links = []
        self.equations = 0
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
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


def check_site(root):
    root = root.resolve()
    pages = {path: Page(path) for path in root.rglob("*.html")}
    methods = root / "methods.html"
    if root / "index.html" not in pages or methods not in pages or not pages[methods].equations:
        raise ValueError("Expected an index and a methods page with native MathML")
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
