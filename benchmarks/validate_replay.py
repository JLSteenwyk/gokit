"""Independently check gene evidence and detect a silent study-file substitution."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from collections import defaultdict
from functools import cache
from pathlib import Path

from benchlib import (
    GO,
    PACKAGES,
    PUBLIC,
    RESULTS,
    WORK,
    read_table,
    save_json,
    sha256,
    single_thread,
    table,
)
from goatools.obo_parser import GODag
from run_public import CLI


def explain(prefix, study, term):
    return [*CLI, "explain", "--run", prefix, "--study-id", study, "--go-id", term, "--json"]


def verify(dag, org, study, target, direct, paths):
    sid = study
    prefix = WORK / "runs" / "isa" / org
    row = json.loads(subprocess.check_output(explain(prefix, sid, target), env=single_thread()))
    if row["verification"] != "replayed":
        raise ValueError("Evidence has not been replayed")
    selected = set((PUBLIC / org / f"{sid}.txt").read_text().splitlines())

    @cache
    def reaches(term):
        return term == target or target in dag[term].get_all_parents()

    members = {g for g, ids in direct.items() if any(reaches(t) for t in ids)}
    witnesses = {g: sorted(t for t in direct[g] if reaches(t)) for g in members & selected}
    if (
        row["gene_sources"] != witnesses
        or row["pop_items"] != sorted(members)
        or row["study_items"] != sorted(witnesses)
        or len(members) != row["pop_count"]
        or len(witnesses) != row["study_count"]
    ):
        raise ValueError("GOATOOLS membership verification failed")
    sources = {t for terms in witnesses.values() for t in terms}
    if sources != set(row["paths"]):
        raise ValueError("Missing path")
    for src, path in row["paths"].items():
        node = src
        for start, rel, end in path:
            if start != node or rel != "is_a" or dag[end] not in dag[node].parents:
                raise ValueError(f"Incorrect evidence path for {src}")
            node = end
        if node != target:
            raise ValueError(f"Path does not explain {target}")
    for gene, associations in sorted(witnesses.items()):
        for term in associations:
            chain = [term] + [end for _, _, end in row["paths"][term]]
            paths.append(
                [
                    org,
                    study,
                    gene,
                    target,
                    term,
                    len(chain) - 1,
                    " is_a ".join(chain),
                    " is_a ".join(dag[t].name for t in chain),
                ]
            )
    direct_n = sum(target in ids for ids in witnesses.values())
    return {
        "species": org,
        "study": sid,
        "term": target,
        "name": row["name"],
        "population_hits": len(members),
        "study_hits": len(witnesses),
        "direct": direct_n,
        "inherited_only": len(witnesses) - direct_n,
        "source_terms": len(sources),
        "nonempty_paths": len(sources - {target}),
        "family": row["family_size"],
        "expected": row["expected"],
        "fold": row["fold_enrichment"],
        "p": row["p_uncorrected"],
        "bh": row["p_adjusted"],
        "direction": row["direction"],
        "table": row["contingency_table"],
    }


def substitute(term):
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        # Preserve the relative paths recorded by the public run. Never modify real inputs.
        data = Path(tmp) / "public" / "fly"
        shutil.copytree(PUBLIC / "fly", data)
        shutil.copy2(GO, data.parent / GO.name)
        folder = Path(tmp) / "runs" / "isa"
        prefix = folder / "fly"
        original = WORK / "runs" / "isa" / "fly"
        shutil.copytree(original, prefix)
        shutil.copy2(original.with_suffix(".manifest.json"), folder)
        args = explain(prefix, "higher", term)
        initial = json.loads(subprocess.check_output(args, env=single_thread()))
        if initial["verification"] != "replayed":
            raise ValueError("Move broke replay")
        pop = set((data / "population.txt").read_text().splitlines())
        known = {line.split("\t")[0] for line in (data / "direct.tsv").read_text().splitlines()}
        file = data / "higher.txt"
        ids = set(file.read_text().splitlines())
        lower = set((data / "lower.txt").read_text().splitlines())
        old = min(ids - known)
        new = min(pop - known - ids - lower)
        initial_hash = sha256(file)
        file.write_text("".join(s + "\n" for s in sorted((ids - {old}) | {new})))
        result = subprocess.run(args, capture_output=True, text=True, env=single_thread())
        if (
            result.returncode != 1
            or "File changed" not in result.stderr
            or "higher.txt" not in result.stderr
        ):
            raise ValueError("Study edit was not identified")
        rerun = folder / "changed"
        subprocess.run(
            [
                *CLI,
                "enrich",
                "--studies",
                data / "studies.tsv",
                "--population",
                data / "population.txt",
                "--assoc",
                data / "direct.tsv",
                "--obo",
                data.parent / GO.name,
                "--out",
                rerun,
                "--id-type",
                "str",
                "--cache-dir",
                WORK / "cache",
                "--out-formats",
                "tsv",
            ],
            check=True,
            env=single_thread(),
        )
        a, b = (sha256(p / "all_studies.tsv") for p in (original, rerun))
        if a != b or sha256(file) == initial_hash:
            raise ValueError("Control must preserve the table and change the study")
        return {
            "removed": old,
            "added": new,
            "before": initial_hash,
            "after": sha256(file),
            "table_before": a,
            "table_after": b,
            "verification": "rejected_changed_study",
            "study": "higher",
            "species": "fly",
        }


def main():
    dag = GODag(str(GO), prt=None)
    top = {}
    for r in read_table(RESULTS / "public.tsv.gz"):
        if r["policy"] == "isa":
            key = r["species"], r["study"]
            rank = (float(r["bh"]), float(r["p"]), r["GO"])
            if key not in top or rank < top[key]:
                top[key] = rank
    verified, paths = [], []
    for org in PACKAGES:
        direct = defaultdict(set)
        for line in (PUBLIC / org / "direct.tsv").read_text().splitlines():
            gene, terms = line.split("\t")
            direct[gene].update(dag[t].id for t in terms.split(";") if t in dag)
        for (label, study), (_, _, term) in sorted(top.items()):
            if label == org:
                r = verify(dag, org, study, term, direct, paths)
                print(org, study, term, r["direct"], r["inherited_only"], flush=True)
                verified.append(r)
    report = {"replays": verified, "input_substitution": substitute(top["fly", "higher"][2])}
    with table(
        RESULTS / "paths.tsv",
        ["species", "study", "gene", "target", "source", "steps", "go_path", "name_path"],
    ) as f:
        f.writerows(paths)
    save_json(RESULTS / "traceability.json", report)


if __name__ == "__main__":
    main()
