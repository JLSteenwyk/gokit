"""Inspect effective input membership using the same parser as enrichment."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from gokit.cli.inputs import parse_inputs, register_inputs, warn
from gokit.core.inputs import prepare_inputs


def register_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser(
        "validate", help="Check gene IDs, annotation and ontology coverage"
    )
    register_inputs(parser)
    parser.add_argument("--json", action="store_true", help="Emit machine-readable diagnostics")
    parser.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    files, settings = parse_inputs(args)
    info = prepare_inputs(files, settings, Path(args.cache_dir)).diagnostics
    if args.json:
        print(json.dumps(info, indent=2, sort_keys=True))
    else:
        warn(info)
        assoc = info["association"]
        print(
            f"Gene IDs: {info['id_mode']}. Source: {assoc['format']}. "
            f"Negated rows excluded: {assoc.get('negated', 0)}. "
            f"Evidence-filtered rows: {assoc.get('filtered', 0)}."
        )
        for label, row in [("population", info["population"]), *info["studies"].items()]:
            print(
                f"{label}: {row['effective']} effective IDs, "
                f"{row['annotated']} annotated ({row['annotated'] / row['effective']:.1%})"
            )
        print(f"Eligible GO terms: {info['population']['eligible_terms']}")
    return 0
