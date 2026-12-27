"""Typeset the release, extra methods and compact views of nine supporting tables."""

from __future__ import annotations

import argparse
import csv
import json
import os
import re

from evidence import CASES, INPUT, PAPER, TABLES, require
from release import PIN, SOURCE, SOURCE_HASH, TAG, verify_sources
from render import SCRIPTS, TEMPLATE, compile_pdf, pandoc

OUT = PAPER / "supplementary"
GUIDE = (OUT / "README.md").read_text()
NAMES = {
    "cold": "CLI, fresh",
    "warm": "CLI, saved",
    "counts": "API, counts",
    "items": "API, members",
    "goatools": "GOATOOLS",
    "legacy": "Earlier rule",
    "upstream": "Original build",
}
GROUPS = ("initial", "review", "development", "release")
SEP = "\n\n"


def prose(markdown):
    # File links are relative to the research tree and remain live in the guide there.
    clean = re.sub(r"\[([^\]]+)\]\(\.\./[^)]*\)", r"\1", markdown)
    return pandoc(clean, "latex", "--shift-heading-level-by=-1")


def section(heading):
    parts = re.split(r"^#{2,3} ", GUIDE, flags=re.MULTILINE)
    (content,) = [p.split("\n", 1)[1] for p in parts if p.startswith(heading)]
    return prose(content.strip())


def rows(code):
    (file,) = TABLES.glob(code + "_*.tsv")
    with file.open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def number(value):
    if value == "NA":
        return "—"
    if str(value).startswith("["):
        return ", ".join(str(i) for i in json.loads(value))
    return f"{int(float(value)):,}"


def fraction(value):
    return "—" if value == "NA" else f"{100 * float(value):.2f}"


def probability(value):
    p = float(value)
    if p >= 0.001:
        return f"{p:.4f}"
    significand, exponent = f"{p:.2e}".split("e")
    return "$" + rf"{significand}\times10^{{{int(exponent)}}}$"


def table(header, content, left=1, size=9.25, breaks=()):
    """Check row widths and allow explicit group breaks."""
    body = []
    for i, record in enumerate([header, *content]):
        require(len(record) == len(header), f"Wrong field count at {i}")
        if i in breaks:
            body.append(r"\addlinespace[3pt]")
        body.append(" & ".join(record) + r" \\")
        if not i:
            body.append(r"\midrule")
    spec = left * "l" + (len(header) - left) * "r"
    return "\n".join(
        [
            r"\par\begingroup\sffamily\color{ink}\setlength{\tabcolsep}{2pt}",
            rf"\fontsize{{{size}}}{{{size + 2.1}}}\selectfont",
            r"\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}" + spec + r"@{}}",
            r"\toprule",
            *body,
            r"\bottomrule\end{tabular*}\par\endgroup",
        ]
    )


def heading(name):
    return r"\section{" + name + "}"


def sub(name):
    return r"\subsection{" + name + "}"


def lead():
    title = TEMPLATE.read_text().splitlines()[0][2:]
    revision = PIN["package_revision"]
    return SEP.join(
        [
            r"{\sffamily\bfseries\color{blue}" + title + r"\par}",
            r"Jacob L. Steenwyk\quad\textbar\quad Independent Researcher, "
            "Berkeley, California, USA",
            heading("Software and data"),
            prose(f"""The supplementary archive contains the MIT-licensed gokit {TAG} source in
`software/{SOURCE}`. The `gokit/` directory contains the study scripts, recorded observations,
tables, documentation and article sources. Table extracts below round values only for display.
Use the tab-delimited files or linked workbook for the complete results.

The software was built at the revision below. The tag includes the preprint and verification
records. The package inputs in both revisions are identical. The full release record is in
`paper/results/release.json`."""),
            r"{\sffamily\small\color{blue}Software build revision}\par{\ttfamily\small "
            + revision
            + "}",
            r"{\sffamily\small\color{blue}Source archive SHA-256}\par{\ttfamily\small "
            + SOURCE_HASH
            + "}",
            sub("Reproducing the study"),
            prose("""From the extracted archive, use a Python 3.10 environment with R, Pandoc and
Tectonic available. The first run retrieves checksum-verified data and any missing typesetting
resources. Installation details and offline options are in `gokit/paper/README.md`."""),
            r"""\begin{verbatim}
cd gokit
python -m pip install -r benchmarks/requirements.txt ../software/"""
            + SOURCE
            + r"""
python paper/scripts/reproduce.py
\end{verbatim}""",
            prose("""The driver checks the installed package, compares 20 newly generated scientific
files against the retained results and reconstructs the article, figures and tables. Resource
measurements are retained separately. The input inventory and licenses appear in
`benchmarks/sources.json` and `benchmarks/reader_sources.json`."""),
            heading("Input transformation"),
            section("Input transformation"),
        ]
    )


def inference():
    return SEP.join(
        [
            heading("Exact inference and comparison"),
            section("Exact inference and comparison"),
            sub("Reproducing the software transition"),
            prose("""Recomputing the development analyses with the installed v0.2.0 wheel reproduced
18 files exactly and changed the reported version alone in two JSON files. Comparisons use the
decompressed contents of gzip files. The before and after digests are in
`benchmarks/replication/v0.2.0/version_check.tsv`. The release analysis retains the same
scientific data, analysis code and statistical definitions."""),
            sub("Guide to results"),
            prose("""Tables S1 and S2 cover the tested populations and sensitivity to graph edges.
Tables S3 and S4 describe the fly findings and evidence behind one selected term per study.
Tables S5 and S5b report simulation outcomes and paired contrasts. Tables S6–S8 document
timing, memory, workload design and variation between series. The article reports
the v0.2.0 timing series as the primary result."""),
        ]
    )


def studies():
    columns = [
        "population",
        "population_annotated",
        "study_size",
        "study_annotated",
        "n",
        "zero_hits",
        "over",
        "under",
        "selected_groups",
    ]
    data = [[r["study"], r["policy"]] + [number(r[k]) for k in columns] for r in rows("S1")]
    edges = rows("S2")
    return SEP.join(
        [
            heading("Table S1. Population, coverage and discoveries"),
            section("[S1 Table."),
            table(
                [
                    "Study",
                    "Policy",
                    "$N$",
                    "Ann.",
                    "$n$",
                    "Ann.",
                    "Tests",
                    "Zero",
                    "Over",
                    "Under",
                    "Groups",
                ],
                data,
                left=2,
                size=8.9,
                breaks=(6, 11),
            ),
            prose("""Zero counts terms without study hits. Over and Under count BH selections in
each direction at 0.05. Each group represents a distinct set of population genes within an aspect.
The two fly lists use the same background within each policy."""),
            heading("Table S2. Sensitivity to inheritance"),
            section("[S2 Table."),
            table(
                ["Study", "Shared", "Lost", "Gained"],
                [[r["study"], r["both"], r["isa_only"], r["part_only"]] for r in edges],
            ),
            sub("Interpreting changes"),
            prose("""The primary run uses subclass edges. Adding part–whole edges can change study
and population counts, including for terms already represented. The new family can also change
adjusted probabilities for terms with unchanged counts. Signed findings contribute once per study,
so a term selected in two lists contributes twice. These totals describe the five lists here."""),
        ]
    )


def fly():
    info = json.loads((INPUT / "traceability.json").read_text())["input_substitution"]
    columns = ["hits", "n", "K", "N"]
    data = [
        [r["study"].capitalize(), r["policy"], r["GO"]]
        + [number(r[k]) for k in columns]
        + [f"{float(r['fold']):.3f}", probability(r["p"]), probability(r["bh"])]
        for r in rows("S3")
    ]
    replay = [
        [
            CASES[r["case"]],
            r["GO"],
            f"{float(r['expected']):.2f}",
            r["study_hits"],
            r["direct"],
            r["inherited_only"],
            r["nonempty_paths"],
            probability(r["bh"]),
        ]
        for r in rows("S4")
    ]
    return SEP.join(
        [
            heading("Table S3. Selected fly terms"),
            section("[S3 Table."),
            table(
                ["List", "Policy", "Term", "Hits", "$n$", "$K$", "$N$", "Fold", "$p$", "$q$"],
                data,
                left=3,
                size=9.0,
                breaks=(4, 7, 10),
            ),
            heading("Table S4. Evidence recovered by replay"),
            section("[S4 Table."),
            table(
                ["Study", "Term", "Expected", "Hits", "Direct", "Inherited", "Paths", "$q$"],
                replay,
                left=2,
                size=9.0,
            ),
            sub("One substitution in the higher-ranked list"),
            prose("""SHA-256 prefixes identify the study file and the combined two-list table
in the graphical abstract. Full digests appear in `benchmarks/results/traceability.json`.
Both lists had 250 genes before and after the substitution."""),
            table(
                ["Study file", "Exchanged gene", "Study SHA-256", "Results SHA-256"],
                [
                    [label, info[gene], info[side][:14], info["table_" + side][:14]]
                    for label, gene, side in (
                        ("Original", "removed", "before"),
                        ("Edited", "added", "after"),
                    )
                ],
                left=2,
            ),
        ]
    )


def simulation():
    labels = {
        "sparse": "Sparse",
        "null": "Base",
        "dense": "Dense",
        "signal": "Signals",
        "small": "Small",
        "large": "Large",
        "random_loss": "Random loss",
        "study_loss": "Study loss",
        "background": "Background",
        "fly_null": "Fly null",
    }
    values = ["any", "ci_low", "ci_high", "fdr", "raw_fpr", "power"]
    data = [
        [
            labels[r["scenario"]],
            "Two-sided" if r["mode"] == "both" else "Selected",
            number(r["study"]),
            number(r["events"]),
        ]
        + [fraction(r[k]) for k in values]
        for r in rows("S5")
    ]
    pairs = []
    for r in rows("S5b"):
        contrast = {
            "sparse_legacy": "Sparse",
            "null_legacy": "Base",
            "dense_legacy": "Dense",
            "signal_both": "Signals, full vs. thinned",
        }[r["first"]]
        pairs.append(
            [
                contrast,
                r["metric"].capitalize(),
                number(r["first_larger"]),
                number(r["tie"]),
                number(r["second_larger"]),
                f"{100 * float(r['difference']):.3f}",
                f"{100 * float(r['difference_mcse']):.3f}",
            ]
        )
    return SEP.join(
        [
            heading("Table S5. Simulated performance"),
            prose(r"""Each synthetic design tests both rules on 5,000 draws. An additional
1,000 random fly lists use the two-sided test. The sparse, base and dense nulls use annotation
probabilities of 0.02, 0.10 and 0.35. Signal designs raise the study probability to 0.22 for five
terms against a background of 0.10. Small and large vary study size. Random loss thins all
annotations by half on average. Study loss thins study annotations only. Background adds
2,000 ineligible genes with probability 0.02. These last two designs violate exchangeability.

With $V$ null and $T$ signal rejections, Any is the frequency of $V+T>0$ with 95% Wilson
limits. FDR is mean $V/\max(1,V+T)$. Power is mean sensitivity for the five signals.
FPR uses raw probabilities for null terms."""),
            prose("""Events count studies with at least one discovery. Any, its lower and upper
bounds, FDR, raw false positive rate (FPR) and power are percentages. Selected denotes the
earlier direction-dependent tail. A dash means power is undefined."""),
            table(
                ["Design", "Test", "$n$", "Events", "Any", "Lower", "Upper", "FDR", "FPR", "Power"],
                data,
                left=2,
                size=8.9,
                breaks=(7, 13, 19),
            ),
            heading("Table S5b. Paired simulation contrasts"),
            prose("""Paired contrasts reuse the same simulated draws. Only the selected-tail
rule yielded a discovery in 126 discordant base-null pairs. In the sparse null, the two
rules agreed on all pairs. Removing annotations reduced mean sensitivity, although 14
individual studies improved. Base R recomputes these contrasts from the raw trials."""),
            table(
                [
                    "Contrast",
                    "Outcome",
                    "First larger",
                    "Tied",
                    "Second larger",
                    "Diff. (pp)",
                    "SE (pp)",
                ],
                pairs,
                left=2,
            ),
            prose("""For null studies subtract two-sided from selected-tail outcomes. For signals
subtract thinned from full outcomes using the two-sided test. Differences and Monte Carlo
standard errors are in percentage points (pp). Each contrast uses 5,000 pairs."""),
        ]
    )


def timings():
    times = []
    for r in rows("S6"):
        times.append(
            [
                r["case"].capitalize(),
                NAMES[r["mode"]],
                number(r["rows"]),
                *[f"{float(r['elapsed_s_' + k]):.3f}" for k in ("q1", "median", "q3")],
                f"{float(r['peak_mib_median']):.1f}",
                f"{float(r['studies_per_s_median']):.2f}",
            ]
        )
    keys = [
        "population",
        "terms",
        "n_studies",
        "study_size",
        "depth",
        "parents",
        "direct_per_gene",
        "memberships",
    ]
    design = [[r["case"].capitalize()] + [number(r[k]) for k in keys] for r in rows("S7")]
    return SEP.join(
        [
            heading("Table S6. Performance of gokit " + TAG),
            prose("""Each condition uses seven fresh processes with varied Python hash seeds.
Wall times include imports, graph parsing and writing results for the command line. Fresh
runs build an ontology cache. Saved runs verify and reuse it. Python API timing starts
after loading and graph construction. Both tools return gene members in the matched
comparison. GOATOOLS records also refer to ontology objects. RSS is the process high-water
mark including imports and preloaded data. Concurrent machine activity was uncontrolled.
All trials, including long runs, are retained. Profiler runs are separate."""),
            table(
                [
                    "Case",
                    "Mode",
                    "Rows",
                    "Q1 (s)",
                    "Median (s)",
                    "Q3 (s)",
                    "RSS (MiB)",
                    "Studies/s",
                ],
                times,
                left=2,
                breaks=(3, 5, 10, 12, 14, 19),
            ),
            prose("""Q1 and Q3 are wall time quartiles. RSS and studies per second are medians.
API, members and API, counts denote gokit. The original build and the earlier rule comparison
use a separate historical analysis."""),
            heading("Table S7. Workload parameters"),
            section("[S7 Table."),
            table(
                [
                    "Case",
                    "Genes",
                    "Terms",
                    "Lists",
                    "Size",
                    "Depth",
                    "Parents",
                    "Direct",
                    "Memberships",
                ],
                design,
            ),
            prose("""Direct denotes simulated assignments per gene. Memberships counts propagated
gene–term pairs in public workloads. Size gives genes per list. Dashes mark fields that do
not apply to the corresponding specification."""),
        ]
    )


def series():
    records = rows("S8")
    revisions = {}
    times = {}
    for r in records:
        label = r["series"]
        revisions[label] = r["revision"]
        times.setdefault((r["case"], r["mode"]), {})[label] = r["elapsed_s_median"]
    require(tuple(revisions) == GROUPS and len(times) == 20 and len(records) == 80, "S8 design")
    display = [
        [case.capitalize(), NAMES[mode]] + [f"{float(sec[g]):.3f}" for g in GROUPS]
        for (case, mode), sec in times.items()
    ]
    return SEP.join(
        [
            heading("Table S8. Repeated timing series"),
            section("[S8 Table."),
            sub("Median wall time in seconds"),
            table(
                ["Case", "Mode", "Initial", "Review", "Development", "Release"],
                display,
                left=2,
                breaks=(3, 5, 10, 12, 14, 19),
            ),
            sub("Software revision for each column"),
            table(
                ["Series", "Revision"],
                [
                    [label.capitalize(), r"\texttt{" + commit + "}"]
                    for label, commit in revisions.items()
                ],
                left=2,
            ),
            prose("""Each cell represents seven fresh processes. The analysis uses four series of
140 processes each. The TSV includes all 80 condition summaries with memory, throughput,
load and elapsed-time quartiles. Time differences across columns are descriptive."""),
            heading("Data and credits"),
            section("Supporting data and credits"),
        ]
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    verify_sources()
    os.environ["SOURCE_DATE_EPOCH"] = "1798243200"
    pages = [lead(), inference(), studies(), fly(), simulation(), timings(), series()]
    tex = (SCRIPTS / "reader.tex.in").read_text()
    tex = tex.replace("__TITLE__", "Supplementary material for gokit " + TAG)
    tex = tex.replace("TECHNICAL NOTE", "SUPPLEMENT")
    tex = tex.replace(
        r"\makeatletter",
        r"""\DeclareMathSizes{8.9}{9}{7}{5}
\DeclareMathSizes{9.0}{9}{7}{5}
\DeclareMathSizes{10.35}{10}{7}{5}
\makeatletter""",
    )
    tex = tex.replace(r"\fontsize{10.7}{13.2}", r"\fontsize{10.35}{12.5}")
    tex = tex.replace("__CONTENT__", ("\n" + r"\clearpage" + "\n").join(pages))
    compile_pdf(tex, OUT / "Supplementary_material.tex", args.offline)
    print(f"Rebuilt {len(pages)} sections with tables S1–S8 and S5b.")


if __name__ == "__main__":
    main()
