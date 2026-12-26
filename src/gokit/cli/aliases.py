"""Shorthand CLI aliases for gokit subcommands."""

from __future__ import annotations

import sys
from collections.abc import Sequence

from gokit.cli.main import main


def _run_with(subcommand: str, argv: Sequence[str] | None = None) -> int:
    args = [subcommand]
    if argv is None:
        args.extend(sys.argv[1:])
    else:
        args.extend(argv)
    return main(args)


def enrich_main(argv: Sequence[str] | None = None) -> int:
    return _run_with("enrich", argv)


def validate_main(argv: Sequence[str] | None = None) -> int:
    return _run_with("validate", argv)


def explain_main(argv: Sequence[str] | None = None) -> int:
    return _run_with("explain", argv)


def plot_main(argv: Sequence[str] | None = None) -> int:
    return _run_with("plot", argv)


def download_main(argv: Sequence[str] | None = None) -> int:
    return _run_with("download", argv)


def report_main(argv: Sequence[str] | None = None) -> int:
    return _run_with("report", argv)
