"""Profile individual stages of a complete run. Exclude profiles from timing summaries."""

from __future__ import annotations

import argparse
import cProfile
import pstats
import tempfile
from pathlib import Path

from benchlib import GO, PUBLIC, WORK, save_json, sha256
from run_performance import synthetic

from gokit.cli.main import main

WATCH = {
    "load_associations",
    "read_ontology",
    "load_or_build_obo_cache",
    "_compute_ancestors",
    "propagate_gene_to_go",
    "_build_go_to_pop_count",
    "run_study",
    "_exact",
    "fisher_probability",
    "adjust_pvalues",
    "pairwise_semantic_similarity",
    "_semantic",
    "_tables",
    "prepare_inputs",
    "write_identical_groups",
    "_canonicalize",
    "_read",
    "_write",
    "write_combined_tsv",
}


def profile(name):
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        root = Path(tmp)
        if name == "plant":
            obo = GO
            src = PUBLIC / "plant"
            extras = [
                "--compare-terms",
                "--group-identical",
                "--compare-semantic",
                "--semantic-metric",
                "lin",
                "--semantic-min-padjsig",
                "0.05",
            ]
        else:
            obo = synthetic(root, name)["obo"]
            src = root
            extras = []
        args = [
            "enrich",
            "--population",
            str(src / "population.txt"),
            "--studies",
            str(src / "studies.tsv"),
            "--assoc",
            str(src / "direct.tsv"),
            "--obo",
            str(obo),
            "--cache-dir",
            str(root / "cache"),
            "--out",
            str(root / "out"),
            "--out-formats",
            "tsv",
            *extras,
        ]
        report = {}
        for mode in ("cold", "warm"):
            from gokit.core.stats import _denominator, _exact

            _exact.cache_clear()
            _denominator.cache_clear()
            pr = cProfile.Profile()
            if pr.runcall(main, args) != 0:
                raise ValueError("Profile workload failed")
            stats = pstats.Stats(pr)
            chosen = {}
            for (file, _, fn), (_cc, nc, tt, ct, _) in stats.stats.items():
                if (fn in WATCH and "src/gokit/" in file) or fn == "<built-in method math.comb>":
                    key = Path(file).name + "." + fn
                    chosen[key] = {"calls": nc, "own_s": tt, "cumulative_s": ct}
            report[mode] = {
                "stages": chosen,
                "seconds": stats.total_tt,
                "probability_cache": _exact.cache_info()._asdict(),
                "table_sha256": sha256(root / "out" / "all_studies.tsv"),
            }
        if report["cold"]["table_sha256"] != report["warm"]["table_sha256"]:
            raise ValueError("Different result under cache reuse")
        return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=WORK / "profile.json")
    args = p.parse_args()
    WORK.mkdir(exist_ok=True, parents=True)
    data = {case: profile(case) for case in ["branched", "plant"]}
    save_json(args.out, data)
