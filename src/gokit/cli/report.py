"""Summarize a verified primary output, with support for historical TSV runs."""

from __future__ import annotations

import argparse
import heapq
from pathlib import Path

from gokit.io.results import find_manifest, primary_output, read_manifest, result_rows

_TABLES = {".tsv", ".jsonl", ".parquet"}


def register_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("report", help="Build a Markdown report for a gokit run")
    parser.add_argument(
        "--run", required=True, help="Run directory, prefix, manifest or primary table"
    )
    parser.add_argument(
        "--out", default="", help="Markdown path. Defaults to a file beside the results."
    )
    parser.add_argument("--top-n", type=int, default=10, help="Top rows across studies")
    parser.set_defaults(func=run)


def _primary(run: Path, manifest: Path | None, data: dict) -> Path:
    selected = run.is_file() and run.suffix in _TABLES
    if manifest and data.get("schema_version") == "2":
        formats = [run.suffix[1:]] if selected else ["tsv", "jsonl", "parquet"]
        path = primary_output(manifest, data, formats)
        if selected and not run.samefile(path):
            raise ValueError("The requested table does not belong to the run")
        return path
    if selected:
        return run
    if run.is_dir():
        if (run / "all_studies.tsv").is_file():
            return run / "all_studies.tsv"
        choices = [p for p in run.glob("*.tsv") if not p.name.endswith(".summary.tsv")]
        if len(choices) == 1:
            return choices[0]
    elif Path(f"{run}.tsv").is_file():
        return Path(f"{run}.tsv")
    raise ValueError("Cannot identify the primary table. Pass its path explicitly.")


def _default_out(run: Path) -> Path:
    if run.is_dir():
        return run / "run_report.md"
    if run.is_file() and run.suffix in _TABLES:
        return run.with_suffix(".report.md")
    return Path(f"{run}.report.md")


def _cell(value):
    return str(value).replace("|", r"\|").replace("\n", " ")


def _build(args):
    if args.top_n <= 0:
        raise ValueError("Use a positive --top-n")
    requested = Path(args.run)
    out = Path(args.out) if args.out else _default_out(requested)
    manifest = find_manifest(requested)
    data = read_manifest(manifest) if manifest else {}
    primary = _primary(requested, manifest, data)
    protected = {primary.resolve()}
    verified = manifest and data.get("schema_version") == "2"
    if manifest:
        protected.add(manifest.resolve())
        if verified:
            for record in data["inputs"] + data["outputs"]:
                protected.add((manifest.parent / record["path"]).resolve())
    if out.resolve() in protected or (
        out.exists() and any(p.is_file() and p.samefile(out) for p in protected)
    ):
        raise ValueError("The report would replace an input, output or manifest")
    count = 0

    def entries():
        nonlocal count
        for row in result_rows(primary):
            count += 1
            prob = float(row["p_adjusted"])
            if not 0 <= prob <= 1:
                raise ValueError("Invalid adjusted p-value in table")
            yield prob, row["go_id"], row.get("study_id", ""), count, row

    top = heapq.nsmallest(args.top_n, entries())
    lines = ["# GOKIT Run Report", "", f"Primary table `{primary}`. Total rows {count:,}.", ""]
    if manifest:
        lines.extend(
            [
                f"Manifest `{manifest}`.",
                "",
                f"Correction `{data.get('method', 'unknown')}` with cutoff "
                f"{data.get('alpha', 'unknown')} in aspect `{data.get('namespace', 'unknown')}`.",
                "",
            ]
        )
    if verified:
        lines.extend(
            [
                f"gokit {data['gokit_version']} used the {data['settings']['alternative']} "
                f"alternative over `{data['settings']['family']}`. Table checksum verified. "
                "Use `gokit explain` to replay input evidence.",
                "",
                "## Study coverage",
                "",
                "| Study | Effective genes | Annotated genes | Terms tested |",
                "|---|---:|---:|---:|",
            ]
        )
        for sid, report in data["diagnostics"]["studies"].items():
            lines.append(
                f"| {_cell(sid)} | {report['effective']} | {report['annotated']} | "
                f"{data['family_sizes'][sid]} |"
            )
        lines.extend(["", *(f"- {_cell(w)}" for w in data["diagnostics"]["warnings"]), ""])
    else:
        lines.extend(["Standalone or historical table. No manifest verification.", ""])
    lines.extend(
        [
            "## Top Terms",
            "",
            "Ranked within the combined output by adjusted p-value. "
            "Each study has a separate correction family.",
            "",
            "| Study | GO | Aspect | Direction | Study hits | Population hits | Adjusted p |",
            "|---|---|---|---|---:|---:|---:|",
        ]
    )
    for prob, goid, sid, _, row in top:
        counts = [
            f"{row.get(k + '_count', '?')}/{row.get(k + '_n', '?')}" for k in ("study", "pop")
        ]
        lines.append(
            f"| {_cell(sid) or 'study'} | {_cell(goid)} | {_cell(row['namespace'])} | "
            f"{_cell(row['direction'])} | {counts[0]} | {counts[1]} | {prob:.6g} |"
        )
    if not top:
        lines.extend(["", "No rows found."])
    if verified:
        lines.extend(["", "## Output Files", "", *(f"- `{r['path']}`" for r in data["outputs"])])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Report written: {out}")
    return 0


def run(args: argparse.Namespace) -> int:
    try:
        return _build(args)
    except (KeyError, TypeError) as exc:
        raise ValueError(f"Invalid result or manifest field: {exc}") from exc
