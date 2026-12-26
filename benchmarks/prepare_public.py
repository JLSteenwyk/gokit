"""Materialize identified datasets from verified public archives, using only the stdlib."""

from __future__ import annotations

import argparse
import csv
import math
import shutil
import sqlite3
import tarfile
import tempfile
import urllib.request
from collections import Counter, defaultdict
from contextlib import closing, contextmanager
from pathlib import Path
from statistics import fmean

from benchlib import DOWNLOADS, GO, PACKAGES, PUBLIC, RESULTS, SOURCE, save_json, sha256

ASPECTS = {"BP": "biological_process", "CC": "cellular_component", "MF": "molecular_function"}


def fetch(offline=False, *, sources=SOURCE):
    DOWNLOADS.mkdir(parents=True, exist_ok=True)
    for name, spec in sources.items():
        path = DOWNLOADS / name
        if path.exists():
            if sha256(path) != spec["sha256"]:
                raise ValueError(f"Wrong checksum for {path}. Move it aside before retrying.")
            continue
        if offline:
            raise FileNotFoundError(f"Missing verified source {path} in offline mode")
        errors = []
        for url in spec["urls"]:
            print("Fetching", url, flush=True)
            with tempfile.NamedTemporaryFile(dir=DOWNLOADS, delete=False) as scratch:
                tmp = Path(scratch.name)
            try:
                with urllib.request.urlopen(url, timeout=120) as src, tmp.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
                if sha256(tmp) != spec["sha256"]:
                    raise ValueError("source checksum mismatch")
                tmp.replace(path)
                break
            except (OSError, ValueError) as exc:
                errors.append(f"{url} ({exc})")
            finally:
                tmp.unlink(missing_ok=True)
        else:
            raise RuntimeError("Could not obtain " + name + "\n" + "\n".join(errors))


@contextmanager
def database(package):
    """Extract only the required SQLite member into a private temporary directory."""
    name = f"{package}_3.22.0.tar.gz"
    member = f"{package}/inst/extdata/{package.removesuffix('.db')}.sqlite"
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "data.sqlite"
        with tarfile.open(DOWNLOADS / name, mode="r|gz") as archive:
            for obj in archive:
                if obj.name == member and obj.isfile():
                    with archive.extractfile(obj) as src, path.open("wb") as dst:
                        shutil.copyfileobj(src, dst)
                    break
            else:
                raise ValueError("Missing " + member)
        with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)) as conn:
            meta = dict(conn.execute("SELECT name, value FROM metadata"))
            if meta["GOSOURCEDATE"] != SOURCE[name]["go_source_date"]:
                raise ValueError("Unexpected GO release date in " + package)
            yield conn, {k: v for k, v in meta.items() if k.endswith("SOURCEDATE")}


def ontology():
    """Reconstruct an OBO subset from GO.db. No regulations or synthetic root."""
    with database("GO.db") as (db, dates):
        terms = {
            i: (go, name, ns)
            for i, go, name, ns in db.execute("SELECT _id, go_id, term, ontology FROM go_term")
            if ns in ASPECTS
        }
        lines = defaultdict(set)
        stats = Counter(active_terms=len(terms))
        for ns in ASPECTS:
            sql = f"SELECT _id, _parent_id, relationship_type FROM go_{ns.lower()}_parents"
            for node, parent, relation in db.execute(sql):
                if node not in terms or parent not in terms or terms[node][2] != terms[parent][2]:
                    stats["outside_aspect_or_root"] += 1
                elif relation in {"isa", "part of"}:
                    edge = "is_a:" if relation == "isa" else "relationship: part_of"
                    lines[node].add(f"{edge} {terms[parent][0]}")
                    stats[relation] += 1
                else:
                    stats["excluded_" + relation] += 1
        for node, alt in db.execute(
            "SELECT _id, secondary FROM go_synonym WHERE secondary IS NOT NULL"
        ):
            if node in terms:
                lines[node].add("alt_id: " + alt)
                stats["alt_ids"] += 1
        with GO.open("w", encoding="utf-8", newline="\n") as f:
            print(
                "format-version: 1.2\ndata-version: releases/2025-07-22\n"
                "remark: Derived from GO.db 3.22.0 by gokit, active terms and obsolete IDs, "
                "is_a and part_of. Gene Ontology Consortium, CC BY 4.0.\n",
                file=f,
            )
            for node, (go, name, ns) in sorted(terms.items(), key=lambda pair: pair[1][0]):
                print(
                    "[Term]",
                    "id: " + go,
                    "name: " + name,
                    "namespace: " + ASPECTS[ns],
                    *sorted(lines[node]),
                    "",
                    sep="\n",
                    file=f,
                )
            for go, name, ns in db.execute(
                "SELECT go_id, term, ontology FROM go_obsolete ORDER BY go_id"
            ):
                print(
                    "[Term]",
                    "id: " + go,
                    "name: " + name,
                    "namespace: " + ASPECTS[ns],
                    "is_obsolete: true",
                    "",
                    sep="\n",
                    file=f,
                )
                stats["obsolete_ids"] += 1
    return {"dates": dates, **stats, "sha256": sha256(GO)}


def fly_studies():
    with (DOWNLOADS / "pasilla_sample_annotation.csv").open() as handle:
        layout = {
            r["file"].removesuffix("fb"): (r["type"], r["condition"])
            for r in csv.DictReader(handle)
        }
    with (DOWNLOADS / "pasilla_gene_counts.tsv").open() as handle:
        reader = csv.reader(handle, delimiter="\t")
        names = next(reader)[1:]
        if set(names) != set(layout) or len(names) != 7:
            raise ValueError("Counts and sample metadata disagree")
        rows = {row[0]: list(map(int, row[1:])) for row in reader}
        if len(rows) != 14599:
            raise ValueError("Missing or duplicate FlyBase IDs")
    totals = [sum(col) for col in zip(*rows.values(), strict=True)]
    groups = defaultdict(list)
    for i, name in enumerate(names):
        groups[layout[name]].append(i)
    score = {}
    for gene, counts in rows.items():
        if sum(n >= 10 for n in counts) < 3:
            continue
        scaled = [
            math.log2(1 + n * 1_000_000 / total) for n, total in zip(counts, totals, strict=True)
        ]
        means = {k: fmean(scaled[i] for i in ix) for k, ix in groups.items()}
        score[gene] = fmean(
            means[typ, "treated"] - means[typ, "untreated"] for typ in ("single-read", "paired-end")
        )
    ranked = sorted(score, key=lambda gene: (score[gene], gene))
    info = {
        "library_counts": dict(zip(names, totals, strict=True)),
        "lower_max": score[ranked[249]],
        "upper_min": score[ranked[-250]],
        "original_genes": len(rows),
    }
    return set(ranked), {"higher": set(ranked[-250:]), "lower": set(ranked[:250])}, info


def choose(db, org):
    if org == "fly":
        ids = db.execute("SELECT _id, flybase_id FROM flybase")
        members, groups, info = fly_studies()
    elif org == "plant":
        ids = list(db.execute("SELECT _id, gene_id FROM genes"))
        members = {gene for _, gene in ids}
        groups = {
            label: {g for g in members if g.startswith(prefix)}
            for label, prefix in (("chloroplast", "ATCG"), ("mitochondrial", "ATMG"))
        }
        info = {}
    else:
        rows = list(
            db.execute(
                "SELECT DISTINCT _id, systematic_name, chromosome FROM sgd "
                "JOIN chromosome_features USING (_id) JOIN genes USING (_id) "
                "WHERE systematic_name <> '' AND chromosome <> ''"
            )
        )
        lengths = dict(db.execute("SELECT * FROM chrlengths"))
        if lengths["chrM"] != 85779 or len(lengths) != 17 or (15, "Q0045", "17") not in rows:
            raise ValueError("Check yeast chromosome assignment")
        ids = [(i, gene) for i, gene, _ in rows]
        members = {gene for _, gene in ids}
        groups = {"mitochondrial": {g for _, g, chrom in rows if chrom == "17"}}
        info = {}
    mapping = defaultdict(set)
    reverse = defaultdict(set)
    for i, gene in ids:
        if gene in members:
            mapping[i].add(gene)
            reverse[gene].add(i)
    info.update(
        {
            "multiple_database_rows": sum(len(v) > 1 for v in reverse.values()),
            "multiple_gene_ids": sum(len(v) > 1 for v in mapping.values()),
            "missing_gene_ids": len(members - reverse.keys()),
        }
    )
    return mapping, members, groups, info


def lines(path, values):
    path.write_text("".join(value + "\n" for value in values), encoding="utf-8", newline="\n")


def prepare(org, package):
    out = PUBLIC / org
    out.mkdir(parents=True, exist_ok=True)
    with database(package) as (db, dates):
        mapping, members, groups, info = choose(db, org)
        positive = defaultdict(set)
        evidence = Counter()
        for ns in ASPECTS:
            for i, go, code in db.execute(f"SELECT _id, go_id, evidence FROM go_{ns.lower()}"):
                if i in mapping:
                    evidence[code] += 1
                    if code != "ND":
                        for gene in mapping[i]:
                            positive[gene].add(go)
    lines(out / "population.txt", sorted(members))
    lines(out / "direct.tsv", (f"{g}\t{';'.join(sorted(positive[g]))}" for g in sorted(positive)))
    lines(out / "studies.tsv", (f"{k}\t{k}.txt" for k in groups))
    for study, genes in groups.items():
        lines(out / f"{study}.txt", sorted(genes))
    files = ["population.txt", "direct.tsv", "studies.tsv", *[f"{k}.txt" for k in groups]]
    return {
        "package": package,
        "dates": dates,
        "population": len(members),
        "annotated": len(positive),
        "study": {k: len(s) for k, s in groups.items()},
        "study_annotated": {k: len(s & positive.keys()) for k, s in groups.items()},
        "direct_pairs": sum(map(len, positive.values())),
        "evidence_before_filter": evidence,
        "sha256": {f: sha256(out / f) for f in files},
        **info,
    }


def main(offline=False):
    fetch(offline)
    PUBLIC.mkdir(exist_ok=True, parents=True)
    record = {"ontology": ontology()}
    for org, package in PACKAGES.items():
        record[org] = prepare(org, package)
        print(org, record[org]["population"], record[org]["study"], flush=True)
    save_json(RESULTS / "public_inputs.json", record)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--offline", action="store_true")
    main(p.parse_args().offline)
