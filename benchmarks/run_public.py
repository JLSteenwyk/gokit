"""Compare the CLI to GOATOOLS under two policies and record every test."""

from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter, defaultdict
from importlib.metadata import version
from pathlib import Path

from benchlib import (
    ALPHA,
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
from goatools.anno.update_association import update_association
from goatools.go_enrichment import GOEnrichmentStudy
from goatools.obo_parser import GODag
from validate_numeric import discrepancy

from gokit.core.inputs import InputSettings, prepare_inputs

POLICIES = {"isa": ("is_a",), "part": ("is_a", "part_of")}
COUNTS = ["study_count", "study_n", "pop_count", "pop_n"]
HEADER = [
    "policy",
    "species",
    "study",
    "GO",
    "NS",
    "name",
    "direction",
    *COUNTS,
    "p",
    "bh",
    *["ref_" + k for k in COUNTS],
    "ref_p",
    "ref_bh",
    "representative",
]
CACHE = WORK / "cache"
CLI = [sys.executable, "-m", "gokit.cli.main"]


def sources(org: str) -> dict[str, Path]:
    root = PUBLIC / org
    members = [line.split("\t") for line in (root / "studies.tsv").read_text().splitlines()]
    return {
        "population": root / "population.txt",
        "association": root / "direct.tsv",
        "obo": GO,
        "studies": root / "studies.tsv",
        **{f"study:{k}": root / v for k, v in members},
    }


def public_cli(org, files, key, policy):
    prefix = WORK / "runs" / key / org
    cmd = [
        *CLI,
        "enrich",
        "--studies",
        files["studies"],
        "--population",
        files["population"],
        "--assoc",
        files["association"],
        "--assoc-format",
        "id2gos",
        "--obo",
        GO,
        "--relationships",
        ",".join(policy),
        "--id-type",
        "str",
        "--go-doi",
        "10.5281/zenodo.16423886",
        "--association-version",
        PACKAGES[org] + "_3.22.0",
        "--cache-dir",
        CACHE,
        "--out",
        prefix,
        "--out-formats",
        "tsv",
        "--group-identical",
        "--compare-terms",
        "--test-direction",
        "both",
        "--method",
        "fdr_bh",
        "--alpha",
        str(ALPHA),
    ]
    if org != "yeast":
        cmd.extend(["--compare-semantic", "--semantic-min-padjsig", str(ALPHA)])
    subprocess.run(cmd, check=True, env=single_thread())
    return prefix


def reference(files, dag, run, policy):
    """Independently parse and propagate the associations before matching engines."""
    direct = {}
    excluded = []
    for line in files["association"].read_text().splitlines():
        gene, terms = line.split("\t")
        ids = terms.split(";")
        excluded.extend((gene, t) for t in ids if t not in dag)
        if current := {dag[t].id for t in ids if t in dag}:
            direct[gene] = current
    if any(t not in run.graph.obsolete for _, t in excluded):
        raise ValueError(f"Unexpected missing terms {excluded}")
    if direct != run.direct:
        raise ValueError("Direct associations differ")
    update_association(direct, dag, {"part_of"} if "part_of" in policy else None, prt=None)
    observed = run.runner.gene_to_go
    diff = {
        g: sorted(v ^ observed.get(g, set())) for g, v in direct.items() if v != observed.get(g)
    }
    if diff or direct.keys() != observed.keys():
        save_json(RESULTS / "propagation_disagreement.json", diff)
        raise ValueError(f"{len(diff)} genes with different propagated terms")
    pop = set(files["population"].read_text().splitlines())
    if pop != run.runner.population_genes:
        raise ValueError("Population parsing mismatch")
    return excluded, GOEnrichmentStudy(
        pop,
        direct,
        dag,
        propagate_counts=False,
        methods=["fdr_bh"],
        alternative="two-sided",
        log=None,
    )


def compare(org, key, sid, records, ref, groups, writer, failures):
    expected = {r.GO: r for r in ref}
    if expected.keys() != records.keys() or len(expected) != len(ref):
        failures.append(
            [key, org, sid, "unmatched terms", sorted(expected.keys() ^ records.keys())]
        )
    max_err = Counter()
    summary = Counter()
    hits, kept = set(), set()
    for term in sorted(records.keys() & expected.keys()):
        row, other = records[term], expected[term]
        counts = [int(row[k]) for k in COUNTS]
        ref_counts = [getattr(other, k) for k in COUNTS]
        # GOATOOLS assigns equality to purified. Compare integer cross-products explicitly.
        delta = other.study_count * other.pop_n - other.study_n * other.pop_count
        sign = "over" if delta > 0 else "under" if delta < 0 else "equal"
        if counts != ref_counts or sign != row["direction"] or row["NS"] != other.NS:
            failures.append([key, org, sid, term, "counts, sign or aspect", counts, ref_counts])
        summary["equal"] += int(sign == "equal")
        raw, adj = float(row["p_uncorrected"]), float(row["p_adjusted"])
        for label, val, refval in (("p", raw, other.p_uncorrected), ("bh", adj, other.p_fdr_bh)):
            absolute, relative, mismatch, threshold = discrepancy(val, float(refval))
            max_err[label + "_abs"] = max(max_err[label + "_abs"], absolute)
            max_err[label + "_rel"] = max(max_err[label + "_rel"], relative)
            if mismatch or threshold or val == 0 or refval == 0:
                failures.append([key, org, sid, term, label, val, float(refval), bool(threshold)])
        if adj <= ALPHA:
            summary[sign] += 1
            hits.add((term, sign))
            kept.add(groups[term])
        summary["zero_hits"] += int(counts[0] == 0)
        writer.writerow(
            [
                key,
                org,
                sid,
                term,
                row["NS"],
                other.name,
                sign,
                *counts,
                raw,
                adj,
                *ref_counts,
                float(other.p_uncorrected),
                float(other.p_fdr_bh),
                groups[term],
            ]
        )
    return {
        "n": len(records),
        "selected": len(hits),
        "over": summary["over"],
        "under": summary["under"],
        "zero_hits": summary["zero_hits"],
        "equal": summary["equal"],
        "selected_groups": len(kept),
        **max_err,
    }, hits


def run_one(org, key, dag, writer, failures):
    files, policy = sources(org), POLICIES[key]
    prefix = public_cli(org, files, key, policy)
    run = prepare_inputs(
        files, InputSettings(assoc_format="id2gos", id_type="str", relationships=policy), CACHE
    )
    excluded, ref = reference(files, dag, run, policy)
    records = defaultdict(dict)
    for row in read_table(prefix / "all_studies.tsv"):
        study = records[row["study_id"]]
        if row["GO"] in study:
            raise ValueError("Repeated GO ID in primary output")
        study[row["GO"]] = row
    groups = {r["GO"]: r["representative"] for r in read_table(prefix / "term_groups.tsv")}
    report = {
        "studies": {},
        "annotated": len(run.direct),
        "obsolete_exclusions": excluded,
        "propagated_memberships": sum(map(len, run.runner.gene_to_go.values())),
        "unique_groups": len(set(groups.values())),
        "diagnostics": run.diagnostics["warnings"],
        "table_sha256": sha256(prefix / "all_studies.tsv"),
    }
    selected = {}
    for sid, genes in run.studies.items():
        standard = set(files[f"study:{sid}"].read_text().splitlines())
        if genes != standard:
            raise ValueError("Study parsing mismatch")
        result = ref.run_study(standard, log=None)
        summary, hits = compare(org, key, sid, records[sid], result, groups, writer, failures)
        report["studies"][sid] = summary
        selected[sid] = hits
    matrix = list(read_table(prefix / "term_comparison.tsv"))
    for sid, hits in selected.items():
        if hits != {
            (r["GO"], r["study:" + sid]) for r in matrix if r["study:" + sid] in {"over", "under"}
        }:
            raise ValueError("Direction matrix disagrees with selected terms")
    report["shared_any_direction"] = sum(int(r["n_significant"]) > 1 for r in matrix)
    if org != "yeast" and any(s["over"] for s in report["studies"].values()):
        pair = next(
            r
            for r in read_table(prefix / "semantic_pair_summary.tsv")
            if r["study_a"] != r["study_b"]
        )
        over = [{t for t, d in terms if d == "over"} for terms in selected.values()]
        expanded = [
            s.union(
                *(dag[t].get_all_parents() if key == "isa" else dag[t].get_all_upper() for t in s)
            )
            for s in over
        ]
        common = len(set.intersection(*expanded))
        union = len(set.union(*expanded))
        if (
            int(pair["expanded_overlap_terms"]) != common
            or int(pair["expanded_union_terms"]) != union
        ):
            raise ValueError("Ancestor overlap disagreement")
        report.update(
            {
                "shared_over": len(set.intersection(*over)),
                "expanded_overlap": common,
                "expanded_union": union,
                "jaccard": common / union,
            }
        )
    if org == "plant" and key == "isa":
        replay(prefix, records, selected, run)
    return report, selected


def replay(prefix, records, selected, run):
    sid = "chloroplast"
    term = min(
        (t for t, d in selected[sid] if d == "over"),
        key=lambda t: (float(records[sid][t]["p_adjusted"]), t),
    )
    out = subprocess.check_output(
        [*CLI, "explain", "--run", prefix, "--study-id", sid, "--go-id", term, "--json"],
        env=single_thread(),
    )
    row = json.loads(out)
    if row["verification"] != "replayed" or set(row["study_items"]) != {
        g for g in run.studies[sid] if term in run.runner.gene_to_go.get(g, set())
    }:
        raise ValueError("Replay failed")
    row["direct_hits"] = sum(term in terms for terms in row["gene_sources"].values())
    row["inherited_only_hits"] = row["study_count"] - row["direct_hits"]
    # Avoid redistributing all gene mappings. Keep the summary, regenerate traces locally.
    for k in ("paths", "gene_sources", "study_items", "pop_items"):
        del row[k]
    save_json(RESULTS / "public_replay.json", row)


def main():
    dag = GODag(str(GO), optional_attrs={"relationship"}, prt=None)
    failures = []
    report = {"versions": {d: version(d) for d in ("goatools", "gokit", "scipy", "statsmodels")}}
    selections = {}
    with table(RESULTS / "public.tsv.gz", HEADER) as writer:
        for key in POLICIES:
            report[key], selections[key] = {}, {}
            for org in PACKAGES:
                data, hits = run_one(org, key, dag, writer, failures)
                report[key][org] = data
                selections[key][org] = hits
                print(
                    key,
                    org,
                    {s: r["selected"] for s, r in data["studies"].items()},
                    "disagreements",
                    len(failures),
                    flush=True,
                )
            common = set.intersection(
                *[
                    {t for t, d in selections[key][org]["mitochondrial"] if d == "over"}
                    for org in ("plant", "yeast")
                ]
            )
            report[key]["mitochondrial_shared_over"] = sorted(common)
    report["sensitivity"] = {}
    for org in PACKAGES:
        for sid, primary in selections["isa"][org].items():
            extra = selections["part"][org][sid]
            report["sensitivity"][org + "_" + sid] = {
                "both": len(primary & extra),
                "isa_only": len(primary - extra),
                "part_only": len(extra - primary),
            }
    report["disagreements"] = failures
    save_json(RESULTS / "public.json", report)
    if failures:
        raise ValueError(f"{len(failures)} disagreements. See public.json.")


if __name__ == "__main__":
    main()
