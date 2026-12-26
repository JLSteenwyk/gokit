"""Check external GO annotation excerpts and adversarial negation examples separately."""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import tempfile
from io import StringIO
from pathlib import Path

from benchlib import BASE, DOWNLOADS, RESULTS, save_json
from goatools.anno.gaf_reader import GafReader
from goatools.anno.gpad_reader import GpadReader
from prepare_public import fetch

from gokit.io.assoc import load_associations


def pairs(data):
    return {(gene, term) for gene, terms in data.mapping.items() for term in terms}


def fingerprint(memberships):
    ordered = "".join(f"{gene}\t{term}\n" for gene, term in sorted(memberships))
    return hashlib.sha256(ordered.encode("utf-8")).hexdigest()


def verify_excerpt(path):
    """Check GOATOOLS records directly, including the evidence vocabulary on disk."""
    is_gaf = path.suffix == ".gaf"
    log = logging.getLogger()
    capture = logging.StreamHandler(StringIO())
    log.addHandler(capture)
    try:
        if is_gaf:
            reference = GafReader(str(path), prt=None).associations
        else:
            with path.open(encoding="utf-8") as stream:
                reference = GpadReader(stream).associations
    finally:
        log.removeHandler(capture)
    # The MGI excerpt has nonstandard header keys. Retain this limitation.
    header_warning = "Failed to validate header as GAF" in capture.stream.getvalue()
    raw_n = sum(1 for row in path.read_text().splitlines() if row and not row.startswith("!"))
    gout = load_associations(path)
    if raw_n != len(reference) or gout.counts["rows"] != raw_n or gout.invalid_lines:
        raise ValueError(f"Differing input row counts in {path.name}")
    summary = {
        "version": gout.version,
        "rows": raw_n,
        "duplicate_pairs": gout.counts["duplicates"],
        "goatools_header_diagnostic": header_warning,
        "policies": {},
    }
    evidence = "ISO" if is_gaf else "ECO:0000266"
    for policy, kwargs in (
        ("all", {}),
        ("keep_" + evidence, {"include_evidence": {evidence}}),
        ("drop_" + evidence, {"exclude_evidence": {evidence}}),
    ):
        expected = set()
        for row in reference:
            code = row.Evidence_Code if is_gaf else row.ECO
            if "NOT" in row.Qualifier:
                continue
            if policy != "all" and (code == evidence) != policy.startswith("keep_"):
                continue
            expected.add((row.DB_ID, row.GO_ID))
        got = pairs(load_associations(path, **kwargs))
        if got != expected:
            raise ValueError(f"Different {policy} memberships in {path.name}")
        summary["policies"][policy] = {"pairs": len(got), "sha256": fingerprint(got)}
    return summary


def verify_negation(path):
    """The GO rule challenges contain deliberate errors. Only test NOT semantics."""
    is_gaf = path.suffix == ".gaf"
    lines = path.read_text().splitlines()
    header = next(line for line in lines if line.startswith(("!gaf-version", "!gpad-version")))
    negatives = []
    signed = set()
    for row in lines:
        if not row.strip() or row.startswith("!"):
            continue
        fields = row.split("\t")
        if "NOT" not in fields[3 if is_gaf else 1].split("|"):
            continue
        negatives.append(row)
        if is_gaf:
            signed.add((fields[0] + ":" + fields[1], fields[4]))
        else:
            signed.add((fields[0], fields[3]))
    if len(negatives) != 3 or len(signed) != 3:
        raise ValueError("Expected three distinct negative controls")
    with tempfile.TemporaryDirectory() as tmp:
        isolated = Path(tmp) / path.name
        isolated.write_text("\n".join([header, *negatives]) + "\n")
        standalone = load_associations(isolated, id_style="qualified")
        if standalone.mapping or standalone.counts["negated"] != len(negatives):
            raise ValueError("An isolated negative was retained or misclassified")
        isolated.write_text("\n".join(line for line in lines if line not in negatives) + "\n")
        remaining = load_associations(isolated, id_style="qualified")
    full = load_associations(path, id_style="qualified")
    if full.counts["negated"] != len(negatives) or full.mapping != remaining.mapping:
        raise ValueError(f"Negative annotations changed retained memberships in {path.name}")
    if not signed <= pairs(remaining):
        raise ValueError("Expected a separate positive for each negative control")
    return signed, {
        "version": full.version,
        "negated": len(negatives),
        "negative_only_pairs": len(pairs(standalone)),
        "separate_positive_retained": len(signed),
        "negative_pairs_sha256": fingerprint(signed),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    sources = json.loads((BASE / "reader_sources.json").read_text())
    fetch(args.offline, sources=sources)
    result = {"excerpts": {}, "negation": {}}
    controls = []
    for name, source in sources.items():
        path = DOWNLOADS / name
        if source["role"] == "positive memberships":
            result["excerpts"][name] = verify_excerpt(path)
        else:
            signed, summary = verify_negation(path)
            controls.append(signed)
            result["negation"][name] = summary
    if len(controls) != 2 or controls[0] != controls[1]:
        raise ValueError("GAF and GPAD test cases differ")
    save_json(RESULTS / "readers.json", result)
    print("Verified positive memberships, evidence filters and paired negation controls")


if __name__ == "__main__":
    main()
