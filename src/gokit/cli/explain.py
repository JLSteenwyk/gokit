"""Explain a validated result in text or JSON."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from gokit.core.explanation import describe, replay, select_family
from gokit.io.results import find_manifest, primary_output, read_manifest, result_rows


def register_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("explain", help="Trace one term to counts, tests and genes")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--run", help="Run prefix, directory, primary table or schema 2 manifest")
    group.add_argument("--result-json", help="Standalone result object or JSONL file (no replay)")
    parser.add_argument("--go-id", help="GO ID, required for multi-row results")
    parser.add_argument("--study-id", help="Study ID for a batch")
    parser.add_argument("--json", action="store_true", help="Write machine-readable output")
    parser.add_argument(
        "--no-replay",
        action="store_true",
        help="Check only the result digest. Useful if inputs have moved.",
    )
    parser.set_defaults(func=run)


def _load(args):
    if args.result_json:
        row, _ = select_family(result_rows(Path(args.result_json)), args.go_id, args.study_id)
        return describe(row)
    run_path = Path(args.run)
    manifest = find_manifest(run_path)
    if not manifest:
        raise ValueError("Missing manifest. Use --result-json for standalone data.")
    data = read_manifest(manifest)
    if data.get("schema_version") != "2":
        raise ValueError(
            "Schema 1 has insufficient replay metadata. "
            "Use --result-json with the original JSONL output for counts only."
        )
    if run_path.is_file() and run_path.suffix in {".tsv", ".jsonl", ".parquet"}:
        path = primary_output(manifest, data, [run_path.suffix[1:]])
        if not run_path.samefile(path):
            raise ValueError("The selected table does not belong to this run")
    else:
        path = primary_output(manifest, data)
    row, family = select_family(result_rows(path), args.go_id, args.study_id)
    info = describe(row)
    info.update(
        method=data["method"],
        alternative=data["settings"]["alternative"],
        family_size=data["family_sizes"][info["study_id"]],
        family=data["settings"]["family"],
        alpha=data["alpha"],
        verification="output-only",
    )
    if not args.no_replay:
        replay(info, family, data, manifest, path)
    return info


def _text(p):
    prefix = f"{p['study_id']} · {p['go_id']} · {p['namespace']}"
    print(prefix + (f" · {p['name']}" if p["name"] else ""))
    print(f"Verification: {p['verification']}")
    print(f"Study: {p['study_count']}/{p['study_n']} ({p['study_frequency']:.3%})")
    print(f"Population: {p['pop_count']}/{p['pop_n']} ({p['population_frequency']:.3%})")
    print(
        f"Expected hits: {p['expected']:.6g}. Fold enrichment: {p['fold_enrichment']:.6g}. "
        f"Direction: {p['direction']}."
    )
    print("Table (study, remainder) × (with term, without term):", p["contingency_table"])
    print(
        f"Fisher alternative: {p['alternative'] or 'unknown'}. "
        f"Raw p: {p['p_uncorrected']:.12g}. Adjusted p: {p['p_adjusted']:.12g}."
    )
    print(f"Correction: {p['method'] or 'unknown'}. Family size: {p['family_size'] or 'unknown'}.")
    if p["study_items"] is not None:
        print("Study hits:", ", ".join(p["study_items"]) or "none")
    if p["paths"] is None:
        print("Original inputs and adjustments were not replayed. Ancestry evidence unavailable.")
        return
    for gene, terms in p["gene_sources"].items():
        print(f"  {gene} <- {', '.join(terms)}")
    for source, steps in p["paths"].items():
        trace = "".join(f" --{rel}--> {parent}" for _, rel, parent in steps)
        print(f"  {source}" + (trace or " (direct)"))


def run(args: argparse.Namespace) -> int:
    try:
        info = _load(args)
    except (KeyError, TypeError) as exc:
        raise ValueError(f"Invalid or incomplete result metadata: {exc}") from exc
    if args.json:
        print(json.dumps(info, indent=2, sort_keys=True, allow_nan=False))
    else:
        _text(info)
    return 0
