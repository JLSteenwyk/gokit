"""Audit BibTeX and manuscript keys locally. Optionally refresh both metadata sources."""

from __future__ import annotations

import argparse
import csv
import html
import json
import re
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

from pybtex.database import parse_file

PAPER = Path(__file__).resolve().parents[1]
CACHE = PAPER.parent / "benchmark_results"
PACKAGES = {"godb", "dm", "at", "sc", "pasilla"}


def norm(value):
    text = html.unescape(re.sub("<.*?>", "", str(value))).replace(r"\&", "&")
    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold()) if c.isalnum())


def check(key, label, left, right):
    if norm(left) != norm(right):
        raise ValueError(f"{key} {label} differs: {left!r} vs {right!r}")


def fetch(folder, key, url, refresh):
    path = CACHE / folder / (key + ".json")
    if refresh or not path.exists():
        req = urllib.request.Request(url, headers={"User-Agent": "gokit-citation-audit/0.2"})
        for retry in range(3):
            try:
                with urllib.request.urlopen(req, timeout=30) as response:
                    answer = json.load(response)
                break
            except OSError:
                if retry == 2:
                    raise
                time.sleep(2**retry)
        if folder == "europe":
            data = next(d for d in answer["resultList"]["result"] if d["source"] == "MED")
        else:
            data = answer["data"]["attributes"] if "data" in answer else answer["message"]
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
        time.sleep(0.4)
    return json.loads(path.read_text())


def registry(row, entry, refresh):
    key, doi = row["key"], row["doi"]
    if not doi:
        if key not in {"R", "holm", "lin"} or not entry.fields.get("url"):
            raise ValueError(f"Missing link for {key}")
        return
    dc = doi.startswith(("10.18129/", "10.5281/", "10.48550/"))
    base = "https://api.datacite.org/dois/" if dc else "https://api.crossref.org/works/"
    data = fetch("source-metadata", key, base + doi, refresh)
    if doi.lower() != (data.get("doi") or data["DOI"]).lower():
        raise ValueError(f"DOI mismatch at {key}")
    if dc:
        short = data["titles"][0]["title"]
        if not row["title"].startswith(short):
            raise ValueError(f"DataCite title mismatch at {key}")
        if key not in PACKAGES:
            check(key, "year", data["publicationYear"], row["year"])
        if key == "pasilla":
            # DataCite lists both creators together. DESCRIPTION separates them.
            check(key, "creators", data["creators"][0]["name"], "Wolfgang Huber Alejandro Reyes")
        else:
            check(key, "creator", data["creators"][0]["name"], row["first_author"])
    else:
        title = data["title"][0]
        if key == "jaccard":
            title = re.sub("<sup>1</sup>", "", title)
        check(key, "title", title, row["title"])
        if key != "fisher":  # 1922 original issue, online record dates from 2018.
            published = data.get("published-print", data.get("published"))
            check(key, "year", published["date-parts"][0][0], row["year"])
        first = dict(data["author"][0])
        if key == "seaborn" and first["given"] == "Michael":
            first["given"] = "Michael L."  # JOSS publisher citation
        check(
            key,
            "creator",
            (first.get("family") or first.get("name")) + first.get("given", ""),
            row["first_author"],
        )
        if key != "goc" and len(data["author"]) != len(entry.persons["author"]):
            raise ValueError(f"Author count differs for {key}")
        check(key, "pages", data.get("page") or data["article-number"], row["pages_or_article"])
        for field, external in (("volume", "volume"), ("number", "issue")):
            check(key, field, data.get(external, ""), entry.fields.get(field, ""))
    if row["pmid"]:
        query = urllib.parse.urlencode(dict(query=f'DOI:"{doi}"', format="json", pageSize=3))
        url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + query
        med = fetch("europe", key, url, refresh)
        check(key, "PMID", med["pmid"], row["pmid"])
        if med["doi"].lower() != doi.lower():
            raise ValueError(f"MEDLINE DOI differs at {key}")
        title = med["title"]
        if key == "ashburner":
            title = title.removesuffix(" The Gene Ontology Consortium.")
        check(key, "MEDLINE title", title, row["title"])
        check(key, "MEDLINE year", med["pubYear"], row["year"])
        check(key, "MEDLINE journal", med["journalTitle"], entry.fields["journal"])
        check(key, "MEDLINE volume", med["journalVolume"], entry.fields["volume"])
        check(key, "MEDLINE issue", med["issue"], entry.fields["number"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", action="store_true", help="check cached or fetched metadata")
    parser.add_argument("--refresh", action="store_true", help="download fresh registry records")
    parser.add_argument("--bib-only", action="store_true")
    args = parser.parse_args()
    entries = parse_file(str(PAPER / "references.bib")).entries
    with (PAPER / "results/citations.tsv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    keys = {row["key"] for row in rows}
    if len(rows) != len(keys) or set(entries) != keys:
        raise ValueError("BibTeX keys and source inventory must match one to one")
    if not args.bib_only:
        cites = set(
            re.findall(
                r"(?<![\w.])@([a-zA-Z]\w*)", (PAPER / "scripts/manuscript.md.in").read_text()
            )
        )
        if cites != keys:
            raise ValueError(f"Missing or unused references: {sorted(cites ^ keys)}")
        rendered = (PAPER / "manuscript.md").read_text().lower()
        for key in keys:
            address = entries[key].fields.get("doi") or entries[key].fields["url"]
            if address.lower() not in rendered:
                raise ValueError(f"Missing rendered reference for {key}")
    for row in rows:
        key = row["key"]
        entry = entries[key]
        fields = entry.fields
        if row["doi"] != fields.get("doi", ""):
            raise ValueError(f"DOI changed for {key}")
        for field in ("title", "year"):
            check(key, field, row[field], fields[field])
        check(key, "pages", row["pages_or_article"], fields.get("pages", ""))
        check(key, "first author", row["first_author"], entry.persons["author"][0])
        if args.registry or args.refresh:
            registry(row, entry, args.refresh)
    print(f"Verified {len(keys)} entries against the citation ledger")
    if args.registry or args.refresh:
        print(
            sum(bool(r["doi"]) for r in rows),
            "DOI records and",
            sum(bool(r["pmid"]) for r in rows),
            "independent MEDLINE records matched",
        )


if __name__ == "__main__":
    main()
