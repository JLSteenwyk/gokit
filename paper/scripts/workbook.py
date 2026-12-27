"""Collect the published table files in an accessible, filterable Excel workbook."""

from __future__ import annotations

import csv
from datetime import datetime
from math import isclose
from pathlib import Path

import openpyxl
import xlsxwriter

TABLES = Path(__file__).resolve().parents[1] / "tables"
BOOK = TABLES / "gokit-tables.xlsx"
NAVY, BLUE, TEAL, PAPER = "#00204D", "#004488", "#006D67", "#F0F6FA"

# Tab name, source file, table title, interpretation, frozen identifier columns.
GUIDE = (
    (
        "Table 1",
        "Table1",
        "Primary results",
        "One is_a analysis per list. Groups count distinct selected memberships "
        "within each aspect.",
        1,
    ),
    (
        "S1",
        "S1_studies",
        "Study coverage and selection",
        "Compare eligible and annotated counts. Policies indicate which edges and "
        "background were used.",
        2,
    ),
    (
        "S2",
        "S2_edges",
        "Sensitivity to inheritance",
        "Selected term and direction pairs retained, lost or gained when adding part_of to is_a.",
        1,
    ),
    (
        "S3",
        "S3_fly",
        "Three terms in two fly lists",
        "n and N are list and population sizes. K is the population hit count. BH "
        "is the adjusted probability.",
        2,
    ),
    (
        "S4",
        "S4_replay",
        "Genes recovered by replay",
        "Direct and inherited-only hits sum to the observed count. One gene can "
        "have several source paths.",
        2,
    ),
    (
        "S5",
        "S5_simulations",
        "Null calibration and sensitivity",
        "Any discovery, Wilson 95% interval, false discovery rate, raw "
        "false-positive rate and power.",
        2,
    ),
    (
        "S5b",
        "S5b_paired",
        "Paired simulation contrasts",
        "First minus second within replicate. Uncertainty is the Monte Carlo "
        "standard error of the mean.",
        2,
    ),
    (
        "S6",
        "S6_performance",
        "Wall time, CPU and memory",
        "Final revision. Seven processes per condition. Times in seconds, peak RSS "
        "in MiB, load over one minute.",
        2,
    ),
    (
        "S7",
        "S7_workloads",
        "Workload design",
        "Synthetic cases vary graph size and density. Public lists share a "
        "background within each species.",
        1,
    ),
    (
        "S8",
        "S8_replication",
        "Repeat measurements",
        "Separate timing series. Compare within each revision. Do not pool timings "
        "from different revisions.",
        1,
    ),
)

# Retain the distinctions between e.g. n (sample) and N (population).
LABELS = {
    "Table 1": [
        "Study",
        "Population",
        "Study size",
        "Tests",
        "Zero hits",
        "Over",
        "Under",
        "Groups",
    ],
    "S1": [
        "Policy",
        "Study",
        "Population",
        "Annotated population",
        "Study size",
        "Annotated study",
        "Tests",
        "Selected",
        "Zero hits",
        "Over",
        "Under",
        "Groups",
    ],
    "S2": ["Study", "Shared", "is_a only", "With part_of only"],
    "S3": [
        "Policy",
        "Study",
        "GO ID",
        "Term",
        "Hits",
        "Study n",
        "Population K",
        "Population N",
        "Fold",
        "Raw p",
        "BH",
    ],
    "S5": [
        "Scenario",
        "Rule",
        "Replicates",
        "Population",
        "Study size",
        "Events",
        "CI low",
        "CI high",
        "Any",
        "Any MCSE",
        "FDR",
        "FDR MCSE",
        "Raw FPR",
        "FPR MCSE",
        "Power",
        "Power MCSE",
    ],
}
UNITS = {
    "elapsed_s": "Wall time (s)",
    "peak_mib": "Peak RSS (MiB)",
    "load_1m": "Load (1 min)",
    "studies_per_s": "Studies/s",
    "cpu_s": "CPU (s)",
    "first_s": "First (s)",
    "subsequent_s": "Later (s)",
    "setup_s": "Setup (s)",
    "inference_s": "Inference (s)",
}


def label(key):
    for metric, name in UNITS.items():
        if key.startswith(metric + "_"):
            return name + " " + key[len(metric) + 1 :].upper()
    return {"GO": "GO ID", "p": "Raw p", "bh": "BH", "difference_mcse": "Difference MCSE"}.get(
        key, key.replace("_", " ").capitalize()
    )


def parse(value):
    try:
        return float(value)
    except ValueError:
        return value


def load(name):
    with (TABLES / (name + ".tsv")).open(encoding="utf-8") as f:
        reader = csv.reader(f, delimiter="\t")
        return next(reader), [[parse(x) for x in row] for row in reader]


def kind(tab, key, value):
    if isinstance(value, str):
        return "text"
    if key in ("p", "bh"):
        return "scientific"
    if (tab == "S5" and key not in {"replicates", "population", "study", "events"}) or key in {
        "difference",
        "difference_mcse",
    }:
        return "fraction"
    if key in ("expected", "fold") or any(key.startswith(k + "_") for k in UNITS):
        return "decimal"
    return "integer"


def build():
    with xlsxwriter.Workbook(BOOK, {"strings_to_formulas": False, "strings_to_urls": False}) as wb:
        wb.set_properties(
            {
                "title": "gokit | Methods tables",
                "author": "Jacob L. Steenwyk",
                "created": datetime(2026, 12, 26),
            }
        )

        def fmt(**opts):
            return wb.add_format(
                {
                    "font_name": "Calibri",
                    "font_size": 11,
                    "valign": "vcenter",
                    "font_color": NAVY,
                    **opts,
                }
            )

        title = fmt(font_size=16, bold=True, bg_color=NAVY, font_color="white", indent=1)
        note = fmt(font_size=10, bg_color=PAPER, text_wrap=True, indent=1)
        header = fmt(bold=True, bg_color=BLUE, font_color="white", text_wrap=True, indent=1)
        nav = fmt(font_color=BLUE, bg_color="#D8F1EE", underline=True, align="center", bold=True)
        index_title = fmt(font_size=11, bold=True, indent=1)
        index_desc = fmt(font_size=10, text_wrap=True)
        formats = {}
        for band, color in enumerate(("#FFFFFF", PAPER)):
            for category, pattern in {
                "integer": "#,##0",
                "scientific": "0.0000E+00",
                "decimal": "#,##0.000",
                "fraction": "0.000%",
                "text": "General",
            }.items():
                formats[band, category] = fmt(
                    bg_color=color,
                    num_format=pattern,
                    indent=1,
                    text_wrap=category == "text",
                    align="left" if category == "text" else "right",
                )
        index = wb.add_worksheet("Contents")
        index.hide_gridlines(2)
        index.set_tab_color(NAVY)
        index.set_column(0, 0, 13)
        index.set_column(1, 1, 35)
        index.set_column(2, 2, 76)
        index.set_row(0, 38)
        index.merge_range(0, 0, 0, 2, "gokit     /     Gene Ontology enrichment tables", title)
        index.set_row(1, 35)
        index.merge_range(
            1,
            0,
            1,
            2,
            "gokit v0.2.0     •     Select a table number to view "
            "or filter its records. "
            "Each sheet links back here.",
            note,
        )
        index.write_row(3, 0, ["Table", "Analysis", "Reading guide"], header)
        index.set_row(3, 24)
        for i, (tab, name, heading, desc, frozen) in enumerate(GUIDE):
            keys, rows = load(name)
            captions = LABELS.get(tab, [label(key) for key in keys])
            if len(captions) != len(keys) or len(set(captions)) != len(keys):
                raise ValueError(f"Header mismatch for {tab}")
            index.set_row(i + 4, 36)
            index.write_url(i + 4, 0, f"internal:'{tab}'!A1", nav, tab)
            index.write(i + 4, 1, heading, index_title)
            index.write(i + 4, 2, desc, index_desc)
            page = wb.add_worksheet(tab)
            page.set_tab_color(BLUE if i < 5 else TEAL)
            page.hide_gridlines(2)
            page.set_landscape()
            page.fit_to_pages(2 if len(keys) > 18 else 1, 0)
            page.repeat_rows(0, 3)
            page.repeat_columns(0, frozen - 1)
            page.set_footer("&Lgokit   /   v0.2.0&R&P  /  &N")
            page.set_row(0, 36)
            page.set_row(1, 40)
            page.set_row(3, 38)
            page.write_url(0, 0, "internal:Contents!A1", nav, "Contents")
            end = min(7, len(keys) - 1)
            page.merge_range(0, 1, 0, end, tab + "    /    " + heading, title)
            page.merge_range(1, 0, 1, end, desc, note)
            page.write_row(3, 0, captions, header)
            page.freeze_panes(4, frozen)
            page.autofilter(3, 0, len(rows) + 3, len(keys) - 1)
            for col, _key in enumerate(keys):
                length = max((len(str(r[col])) for r in rows if isinstance(r[col], str)), default=0)
                width = max(15, min(24, len(captions[col]) + 6), min(46, length + 5))
                page.set_column(col, col, width)
            for n, row in enumerate(rows):
                page.set_row(n + 4, 34 if tab in {"S3", "S4"} else 23)
                for col, (key, value) in enumerate(zip(keys, row, strict=True)):
                    page.write(n + 4, col, value, formats[n % 2, kind(tab, key, value)])
            page.write(len(rows) + 5, 0, "Source", index_title)
            page.merge_range(
                len(rows) + 5, 1, len(rows) + 5, end, "paper/tables/" + name + ".tsv", note
            )
            page.set_row(len(rows) + 5, 24)
        for j, line in enumerate(
            [
                "NA marks quantities outside the design. Output probabilities are "
                "shown using scientific notation. "
                "Commas group thousands.",
                "Percentages use fractional source values. MCSE describes "
                "simulation precision. The study comparisons "
                "are descriptive.",
                "Use tab-delimited data for exact reanalysis. Spreadsheets can round values. "
                "See paper/supplementary/README.md for definitions.",
            ],
            16,
        ):
            index.set_row(j, 32)
            index.merge_range(j, 0, j, 2, line, note)
        index.set_landscape()
        index.fit_to_pages(1, 1)


def verify():
    book = openpyxl.load_workbook(BOOK, data_only=True, read_only=True)
    cells = 0
    try:
        if book.sheetnames != ["Contents", *(s[0] for s in GUIDE)]:
            raise ValueError("Unexpected table inventory")
        for tab, name, *_ in GUIDE:
            keys, expected = load(name)
            actual = book[tab].iter_rows(
                min_row=5, max_row=len(expected) + 4, max_col=len(keys), values_only=True
            )
            for a, b in zip(actual, expected, strict=True):
                for got, value in zip(a, b, strict=True):
                    if got != value and not (
                        isinstance(value, float)
                        and isinstance(got, (int, float))
                        and isclose(got, value, rel_tol=1e-14, abs_tol=0)
                    ):
                        raise ValueError(f"{tab} differs from TSV: {got!r} vs {value!r}")
                    cells += 1
    finally:
        book.close()
    print(f"Verified {cells} workbook data cells against {len(GUIDE)} source tables.")


if __name__ == "__main__":
    build()
    verify()
