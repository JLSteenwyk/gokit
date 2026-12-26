"""Validate the auxiliary hash-seed experiment, including reference rounding drift."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

SEEDS = ("437", "0", "99")
HEADER = "seed\tmethod\tstudy_a\tstudy_b\tgokit\treference\tabsolute_error"
MAX_DRIFT = 2e-15


def inspect(folder: Path):
    """Derive all seed report fields and check the primary ledger byte for byte."""
    lines = (folder / "semantic_seeds.tsv").read_bytes().decode().split("\n")
    if lines.pop(0) != HEADER or lines.pop() != "":
        raise ValueError("Unexpected hash-seed ledger header or line endings")
    expected = {}
    rows = {}
    for seed in SEEDS:
        block = lines[:225]
        del lines[:225]
        table = HEADER.split("\t", 1)[1] + "\n"
        scores = {}
        for line in block:
            label, method, a, b, gokit, ref, error = line.split("\t")
            key = (method, a, b)
            delta = abs(float(gokit) - float(ref))
            if label != seed or delta != float(error) or not delta <= 2e-12:
                raise ValueError(f"Inconsistent semantic comparison for {seed}, {key}")
            scores[key] = (gokit, ref)
            table += line.split("\t", 1)[1] + "\n"
        if len(scores) != 225:
            raise ValueError(f"Missing or duplicated scores for {seed}")
        if seed == "437":
            if table.encode() != (folder / "semantic.tsv").read_bytes():
                raise ValueError("Primary semantic record differs from seed 437")
            primary = scores
        if list(primary) != list(scores) or any(primary[k][0] != v[0] for k, v in scores.items()):
            raise ValueError("Different semantic keys or gokit scores across seeds")
        deltas = [abs(float(r) - float(primary[k][1])) for k, (_, r) in scores.items()]
        expected[seed] = {
            "identical_gokit_scores": len(scores),
            "reference_changes": sum(d > 0 for d in deltas),
            "max_change_in_reference": max(deltas),
            "sha256": hashlib.sha256(table.encode()).hexdigest(),
        }
        rows[seed] = scores
    if lines or expected != json.loads((folder / "semantic_seeds.json").read_text()):
        raise ValueError("Unexpected seed rows or inconsistent hash-seed report")
    return rows


def compare_sweeps(recorded: Path, regenerated: Path, report: Path):
    """Allow changes only in two secondary GOATOOLS Wang columns and their summaries."""
    prior, fresh = inspect(recorded), inspect(regenerated)
    changes = []
    for seed in SEEDS:
        if list(prior[seed]) != list(fresh[seed]):
            raise ValueError("Semantic test pairs or ordering changed")
        for key, (value, old) in prior[seed].items():
            current, new = fresh[seed][key]
            if value != current:
                raise ValueError(f"Changed gokit score for {key}")
            if old == new:
                continue
            d = abs(float(old) - float(new))
            if seed == "437" or key[0] not in {"wang", "wang_part_of"} or not d <= MAX_DRIFT:
                raise ValueError(
                    f"Changed reference value outside permitted range for {seed} {key}"
                )
            changes.append([seed, *key, value, old, new, d])
    with report.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(
            [
                "seed",
                "method",
                "study_a",
                "study_b",
                "gokit",
                "reference_recorded",
                "reference_recomputed",
                "absolute_change",
            ]
        )
        writer.writerows(changes)
    return len(changes)
