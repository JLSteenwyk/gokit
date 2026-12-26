"""report subcommand."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from gokit.io.results import find_manifest, primary_output, read_manifest


def register_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser(
        "report",
        help="Build a consolidated markdown report for a gokit run",
    )
    parser.add_argument("--run", required=True, help="Run directory, output prefix, or TSV file")
    parser.add_argument(
        "--out",
        default="",
        help="Report markdown path (default: <run>/run_report.md)",
    )
    parser.add_argument("--top-n", type=int, default=10, help="Top terms to include")
    parser.set_defaults(func=run)


def _find_primary_tsv(run_path: Path) -> Path:
    if run_path.is_file() and run_path.suffix == ".tsv":
        return run_path
    candidate = Path(str(run_path) + ".tsv")
    if candidate.exists():
        return candidate
    if run_path.is_dir():
        batch = run_path / "all_studies.tsv"
        if batch.exists():
            return batch
        single = sorted(run_path.glob("*.tsv"))
        for p in single:
            if not p.name.endswith(".summary.tsv"):
                return p
    raise FileNotFoundError("Could not locate a primary enrichment TSV for report generation.")


def _read_tsv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def _sort_rows(rows: list[dict[str, str]], top_n: int) -> list[dict[str, str]]:
    def _padj(row: dict[str, str]) -> float:
        raw = row.get("p_adjusted", "1")
        try:
            return float(raw)
        except ValueError:
            return 1.0

    return sorted(
        rows,
        key=lambda r: (_padj(r), r.get("GO", r.get("go_id", ""))),
    )[: max(1, top_n)]


def _default_out(run_path: Path) -> Path:
    if run_path.is_dir():
        return run_path / "run_report.md"
    if run_path.suffix == ".tsv":
        return run_path.with_suffix(".report.md")
    return Path(str(run_path) + ".report.md")


def run(args: argparse.Namespace) -> int:
    run_path = Path(args.run)
    # Accept either existing directories/files or output prefixes.
    out_path = Path(args.out) if args.out else _default_out(run_path)
    manifest_path = find_manifest(run_path)
    manifest = read_manifest(manifest_path) if manifest_path else {}
    try:
        if manifest_path and manifest.get("schema_version") == "2":
            tsv_path = primary_output(manifest_path, manifest, ["tsv"])
        else:
            tsv_path = _find_primary_tsv(run_path)
    except FileNotFoundError:
        print(f"Run path does not exist or no TSV found for report input: {run_path}")
        return 1

    rows = _read_tsv_rows(tsv_path)
    top = _sort_rows(rows, args.top_n)

    lines: list[str] = []
    lines.append("# GOKIT Run Report")
    lines.append("")
    lines.append(f"- Primary table: `{tsv_path}`")
    lines.append(f"- Total rows: `{len(rows)}`")
    if manifest_path:
        lines.append(f"- Manifest: `{manifest_path}`")
    lines.append("")

    if manifest:
        lines.append("## Run Metadata")
        lines.append("")
        lines.append(f"- Command: `{manifest.get('command', 'na')}`")
        lines.append(f"- Created (UTC): `{manifest.get('created_at_utc', 'na')}`")
        lines.append(f"- Method: `{manifest.get('method', 'na')}`")
        lines.append(f"- Alpha: `{manifest.get('alpha', 'na')}`")
        lines.append(f"- Namespace: `{manifest.get('namespace', 'na')}`")
        lines.append("")

    if manifest.get("schema_version") == "2":
        lines.extend(
            [
                f"gokit {manifest['gokit_version']} used the {manifest['settings']['alternative']} "
                f"alternative over {manifest['settings']['family']}.",
                "",
                "## Study coverage",
                "",
                "| Study | Effective genes | Annotated genes | Terms tested |",
                "|---|---:|---:|---:|",
            ]
        )
        for sid, report in manifest["diagnostics"]["studies"].items():
            lines.append(
                f"| {sid} | {report['effective']} | {report['annotated']} | "
                f"{manifest['family_sizes'][sid]} |"
            )
        lines.append("")
        for warning in manifest["diagnostics"]["warnings"]:
            lines.append(f"- {warning}")
        lines.append("")

    lines.append("## Top Terms")
    lines.append("")
    if not top:
        lines.append("No rows found.")
    else:
        is_batch = "study_id" in top[0]
        if is_batch:
            lines.append("| study_id | GO | NS | direction | p_adjusted |")
            lines.append("|---|---|---|---:|---:|")
            for row in top:
                lines.append(
                    f"| {row.get('study_id', '')} | {row.get('GO', '')} | {row.get('NS', '')} | "
                    f"{row.get('direction', '')} | {row.get('p_adjusted', '')} |"
                )
        else:
            lines.append("| GO | NS | direction | p_adjusted |")
            lines.append("|---|---|---|---:|")
            for row in top:
                lines.append(
                    f"| {row.get('GO', '')} | {row.get('NS', '')} | "
                    f"{row.get('direction', '')} | {row.get('p_adjusted', '')} |"
                )
    lines.append("")

    if run_path.is_dir():
        lines.append("## Output Files")
        lines.append("")
        for p in sorted(run_path.rglob("*")):
            if p.is_file() and p.resolve() != out_path.resolve():
                lines.append(f"- `{p.relative_to(run_path)}`")
        lines.append("")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Report written: {out_path}")
    return 0
