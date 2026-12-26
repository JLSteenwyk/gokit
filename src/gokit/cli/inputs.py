"""Shared CLI options for input validation and enrichment."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from gokit.cache.obo_cache import default_cache_dir
from gokit.cli.common import parse_csv_list, require_existing_file
from gokit.core.inputs import InputSettings
from gokit.io.obo import relationship_policy
from gokit.io.study import read_study_manifest


def register_inputs(parser: argparse.ArgumentParser) -> None:
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--study", help="One gene ID per line")
    group.add_argument("--studies", help="Batch list of paths with optional study ID and tab")
    parser.add_argument("--population", required=True, help="All eligible genes, one ID per line")
    parser.add_argument(
        "--assoc", required=True, help="Positive annotations, optionally gzip compressed"
    )
    parser.add_argument(
        "--assoc-format", default="auto", choices=["auto", "gaf", "gpad", "gene2go", "id2gos"]
    )
    parser.add_argument(
        "--assoc-id",
        default="default",
        choices=["default", "local", "qualified"],
        help="GAF and GPAD ID style. GPAD 2 defaults to qualified, other layouts to local.",
    )
    parser.add_argument("--id-type", default="auto", choices=["auto", "str", "int"])
    parser.add_argument(
        "--include-evidence", default="", help="Comma-separated source codes to keep"
    )
    parser.add_argument(
        "--exclude-evidence", default="", help="Comma-separated source codes to omit"
    )
    parser.add_argument(
        "--obo", default="go-basic.obo", help="GO OBO ontology (default: go-basic.obo)"
    )
    parser.add_argument("--namespace", default="all", choices=["all", "BP", "MF", "CC"])
    parser.add_argument(
        "--relationships", default="is_a", help="Comma-separated GO edges: is_a (default), part_of"
    )
    parser.add_argument(
        "--cache-dir", default=str(default_cache_dir()), help="Parsed ontology cache"
    )
    parser.add_argument(
        "--no-propagate-counts",
        action="store_true",
        help="Use only directly assigned terms in the enrichment table",
    )
    parser.add_argument("--strict", action="store_true", help="Treat input warnings as errors")


def parse_inputs(args: argparse.Namespace) -> tuple[dict[str, Path], InputSettings]:
    paths = {"population": args.population, "association": args.assoc, "obo": args.obo}
    if args.study:
        paths["study"] = args.study
    elif args.studies:
        path = require_existing_file(args.studies, "studies")
        paths["studies"] = str(path)
        for name, member in read_study_manifest(path):
            paths[f"study:{name}"] = str(member)
    files = {k: require_existing_file(v, k) for k, v in paths.items()}
    settings = InputSettings(
        assoc_format=args.assoc_format,
        assoc_id=args.assoc_id,
        id_type=args.id_type,
        namespace=args.namespace,
        strict=args.strict,
        relationships=relationship_policy(parse_csv_list(args.relationships)),
        propagate=not args.no_propagate_counts,
        include_evidence=tuple(sorted(set(parse_csv_list(args.include_evidence)))),
        exclude_evidence=tuple(sorted(set(parse_csv_list(args.exclude_evidence)))),
    )
    return files, settings


def warn(diagnostics: dict) -> None:
    for message in diagnostics["warnings"]:
        print("WARNING: " + message, file=sys.stderr)
