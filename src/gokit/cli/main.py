"""Main CLI entrypoint."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from gokit import __version__
from gokit.cli import download, enrich, explain, plot, report, validate


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="gokit", description="GO enrichment toolkit")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    enrich.register_parser(subparsers)
    validate.register_parser(subparsers)
    explain.register_parser(subparsers)
    plot.register_parser(subparsers)
    download.register_parser(subparsers)
    report.register_parser(subparsers)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    args.argv = list(argv) if argv is not None else sys.argv[1:]
    try:
        return int(args.func(args))
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"gokit {args.command}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
