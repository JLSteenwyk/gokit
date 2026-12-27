"""Render the figures and graphical abstract from verified results and witness paths."""

from __future__ import annotations

import os
import textwrap
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from PIL import Image
from pypubfigs import friendly_pal, theme_simple

os.environ.setdefault("SOURCE_DATE_EPOCH", "1798243200")
FOLDER = Path(__file__).resolve().parents[1] / "paper" / "figures"
BLUE, ROSE, GOLD = friendly_pal("contrast_three")
INK, GRAY = friendly_pal("cividis_eight")[0:4:2]
BLACK = friendly_pal("wong_eight")[-1]
WHITE = "white"
FONT = (
    "Arial" if any(f.name == "Arial" for f in font_manager.fontManager.ttflist) else "DejaVu Sans"
)
theme_simple(base_size=9)
plt.rcParams.update(
    {
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
        "svg.hashsalt": "gokit",
        "font.family": FONT,
        "font.size": 9,
        "axes.labelsize": 9,
        "legend.fontsize": 8.7,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "axes.titlesize": 10,
        "axes.linewidth": 0.7,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK,
        "ytick.color": INK,
        "axes.edgecolor": GRAY,
        "hatch.linewidth": 0.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.facecolor": WHITE,
        "axes.facecolor": WHITE,
        "legend.frameon": False,
        "xtick.major.size": 3,
        "ytick.major.size": 3,
        "xtick.major.width": 0.7,
        "ytick.major.width": 0.7,
        "savefig.facecolor": WHITE,
        "savefig.transparent": False,
    }
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def title(fig, x, y, letter, label):
    fig.text(x, y, letter, fontsize=12, weight="bold", color=BLACK, va="center")
    fig.text(x + 0.034, y, label, fontsize=10, weight="bold", color=INK, va="center")


def tidy(ax, axis="x"):
    ax.grid(axis=axis, which="major", lw=0.5, color=GRAY, alpha=0.22)
    ax.set_axisbelow(True)
    if axis == "x":
        ax.spines.left.set_visible(False)
        ax.tick_params(axis="y", length=0, pad=6)


def marker(color, shape, label, face=None):
    return Line2D([], [], lw=0, ms=5, marker=shape, mec=color, mfc=face or color, label=label)


def save(fig, idx):
    FOLDER.mkdir(exist_ok=True, parents=True)
    path = FOLDER / f"Fig{idx}"
    for ext in (".pdf", ".svg", ".png"):
        fig.savefig(path.with_suffix(ext), dpi=320)
    svg = path.with_suffix(".svg")
    svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines()) + "\n")
    # Encode the rendered RGB figure as a lossless, opaque journal TIFF.
    fig.set_dpi(600)
    fig.canvas.draw()
    pixels = np.asarray(fig.canvas.buffer_rgba())
    require((pixels[:, :, 3] == 255).all(), "Unexpected transparency")
    tif = path.with_suffix(".tif")
    Image.fromarray(pixels[:, :, :3]).save(tif, compression="tiff_lzw", dpi=(600, 600))
    with Image.open(tif) as image:
        require(
            image.mode == "RGB"
            and image.size[0] == 4140
            and image.size[1] <= 5250
            and image.info["dpi"] == (600.0, 600.0)
            and tif.stat().st_size < 10_000_000,
            "Check TIFF dimensions, resolution or size",
        )
    plt.close(fig)
    print(f"{path.stem} rendered with {FONT}")


def replay(d):
    fig, axes = plt.subplots(2, 2, figsize=(6.9, 4.15), gridspec_kw={"height_ratios": [1, 1.16]})
    grid = axes[0, 0].get_gridspec()
    axes[0, 0].remove()
    axes[0, 1].remove()
    a = fig.add_subplot(grid[0, :])
    a.set_position([0.022, 0.545, 0.956, 0.36])
    a.set(xlim=(0, 1), ylim=(0, 1))
    a.axis("off")
    title(fig, 0.015, 0.953, "A", "How two annotations contribute one hit")
    paths = d.paths[(d.paths.gene == "FBgn0010097") & (d.paths.study == "higher")].sort_values(
        "steps"
    )
    ids = paths.iloc[-1].go_path.split(" is_a ")
    terms = paths.iloc[-1].name_path.split(" is_a ")
    require(
        len(paths) == 2 and set(paths.source) == set(ids[:2]) and ids[2] == "GO:0032991",
        "Check the example before drawing",
    )
    centres = [0.145, 0.50, 0.855]
    a.text(0.3225, 0.87, paths.gene.iloc[0], weight="bold", ha="center", va="center", fontsize=10)
    a.text(
        0.855,
        0.87,
        "1 inherited hit",
        weight="bold",
        fontsize=10,
        color=BLUE,
        ha="center",
        va="center",
    )
    for i, (x, t, term) in enumerate(zip(centres, ids, terms, strict=True)):
        a.add_patch(
            plt.Rectangle(
                (x - 0.136, 0.04),
                0.272,
                0.45,
                edgecolor=BLUE if i == 2 else GRAY,
                facecolor=WHITE,
                linewidth=1.1 if i == 2 else 0.7,
            )
        )
        a.text(x, 0.351, t, ha="center", va="center", color=BLUE if i == 2 else INK, weight="bold")
        a.text(
            x, 0.177, textwrap.fill(term, 27), ha="center", va="center", fontsize=8.3, linespacing=1
        )
    for x, source in zip(centres[:2], [0.258, 0.387], strict=True):
        a.annotate(
            "", (x, 0.50), (source, 0.815), arrowprops=dict(arrowstyle="-|>", lw=0.85, color=GRAY)
        )
    for x, y in zip(centres[:2], centres[1:], strict=True):
        a.annotate(
            "",
            (y - 0.136, 0.22),
            (x + 0.136, 0.22),
            arrowprops=dict(arrowstyle="-|>", lw=1, color=BLUE),
        )
        a.text((x + y) / 2, 0.35, "is_a", ha="center", va="center", color=BLUE, fontsize=8)
    a.text(0.3225, 0.594, "Direct annotations", ha="center", va="center", color=GRAY, fontsize=8.3)
    a.plot([0.855, 0.855], [0.5, 0.755], lw=0.9, ls=":", color=BLUE)
    title(fig, 0.015, 0.488, "B", "Hits to GO:0032991")
    ax = axes[1, 0]
    ax.set_position([0.101, 0.136, 0.334, 0.237])
    frame = d.replays.iloc[:2]
    y = np.array([1, 0])
    ax.barh(y, frame.direct, height=0.41, facecolor=GOLD, edgecolor=INK, linewidth=0.6)
    ax.barh(
        y,
        frame.inherited_only,
        left=frame.direct,
        height=0.41,
        facecolor=BLUE,
        edgecolor=INK,
        linewidth=0.6,
    )
    for yy, r in zip(y, frame.itertuples(), strict=True):
        ax.text(r.study_hits + 2, yy, f"{r.study_hits}", ha="left", va="center", weight="bold")
        ax.vlines(r.expected, yy - 0.295, yy + 0.295, color=INK, lw=1.8)
    ax.text(
        frame.expected.iloc[0] - 1.8,
        0.5,
        f"{frame.expected.iloc[0]:.1f} expected",
        ha="right",
        va="center",
        fontsize=8.2,
    )
    ax.set(
        xlim=(0, 71),
        xticks=[0, 20, 40, 60],
        ylim=(-0.5, 1.5),
        yticks=y,
        yticklabels=["Higher", "Lower"],
        xlabel="Genes in each list",
    )
    tidy(ax)
    ax.legend(
        handles=[
            Patch(facecolor=GOLD, edgecolor=INK, label="Direct"),
            Patch(facecolor=BLUE, label="Inherited only"),
        ],
        loc="lower left",
        bbox_to_anchor=(-0.04, 1.013),
        ncol=2,
        borderaxespad=0,
        handlelength=1.2,
        handletextpad=0.5,
        columnspacing=1.3,
    )
    title(fig, 0.485, 0.488, "C", "Observed relative to expected")
    ax = axes[1, 1]
    ax.set_position([0.701, 0.136, 0.27, 0.237])
    ax.axvline(1, ls="--", lw=0.9, color=GRAY)
    for sid, delta, shape in (("higher", 0.12, "o"), ("lower", -0.12, "D")):
        subset = d.focus[(d.focus.policy == "isa") & (d.focus.study == sid)]
        for i, row in enumerate(subset.itertuples()):
            c = BLUE if row.fold > 1 else ROSE
            ax.plot(
                row.fold,
                2 - i + delta,
                marker=shape,
                ms=5,
                mec=c,
                mew=1.1,
                mfc=c if row.bh <= 0.05 else WHITE,
                lw=0,
            )
    ax.set_xscale("log", base=2)
    ax.set(
        yticks=[2, 1, 0],
        yticklabels=["GO:0032991", "GO:0005615", "GO:0071840"],
        xlim=(0.105, 5.35),
        ylim=(-0.55, 2.55),
        xlabel="Fold enrichment (log scale)",
    )
    ax.set_xticks([0.125, 0.25, 0.5, 1, 2, 4], ["1/8", "1/4", "1/2", "1", "2", "4"])
    tidy(ax)
    ax.legend(
        handles=[marker(INK, "o", "Higher"), marker(INK, "D", "Lower")],
        ncol=2,
        loc="lower center",
        bbox_to_anchor=(0.36, 1.013),
        borderaxespad=0,
        handlelength=1,
        handletextpad=0.4,
        columnspacing=1.2,
    )
    save(fig, 1)


def simulation(d):
    fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.8))
    left, right = axes
    title(fig, 0.015, 0.935, "A", "Exact test with 12 genes")
    title(fig, 0.513, 0.935, "B", "Global null after BH adjustment")
    left.set_position([0.099, 0.197, 0.336, 0.562])
    right.set_position([0.649, 0.197, 0.32, 0.562])
    cases = d.illustration
    for mode, offset, color, shape in (("both", 0.085, BLUE, "o"), ("legacy", -0.085, ROSE, "D")):
        sample = cases[mode]["cases"]
        left.plot(
            [r["hits"] - offset for r in sample],
            [r["p"] for r in sample],
            lw=0,
            color=color,
            marker=shape,
            ms=5,
        )
        for i, scenario in enumerate(["sparse", "null", "dense", "fly_null"]):
            if scenario == "fly_null" and mode == "legacy":
                continue
            r = d.sim[(d.sim.scenario == scenario) & (d.sim["mode"] == mode)].iloc[0]
            yy = 3 - i + (offset * 1.65 if i != 3 else 0)
            right.errorbar(
                100 * r["any"],
                yy,
                xerr=[[100 * (r["any"] - r.ci_low)], [100 * (r.ci_high - r["any"])]],
                fmt=shape,
                ms=4.6,
                color=color,
                elinewidth=1.1,
                capsize=2.5,
                mew=0.9,
            )
    left.axhline(0.05, ls="--", lw=1, color=GRAY)
    left.set_yscale("log")
    left.set_yticks([0.03, 0.05, 0.1, 0.25, 0.5, 1], ["0.03", "0.05", "0.1", "0.25", "0.5", "1"])
    left.minorticks_off()
    left.set(
        xlim=(-0.4, 4.4),
        xticks=range(5),
        ylim=(0.022, 1.24),
        ylabel="Raw p-value (log scale)",
        xlabel="Hits among four genes",
    )
    tidy(left, "y")
    right.set(
        yticks=[3, 2, 1, 0],
        yticklabels=["2%", "10%", "35%", "Fly"],
        ylim=(-0.55, 3.55),
        xlim=(0, 8.2),
        xticks=[0, 2, 4, 6, 8],
        xlabel="Studies with a discovery (%)",
        ylabel="Null design",
    )
    right.axvline(5, ls="--", lw=1, color=GRAY)
    tidy(right)
    fig.legend(
        handles=[
            marker(BLUE, "o", "Two-sided"),
            marker(ROSE, "D", "Selected tail"),
            Line2D([], [], ls="--", lw=1, color=GRAY, label="Nominal 5%"),
        ],
        ncol=3,
        loc="center",
        bbox_to_anchor=(0.50, 0.823),
        handletextpad=0.55,
        columnspacing=2,
    )
    save(fig, 2)


def timing(d):
    fig, axes = plt.subplots(2, 2, figsize=(6.9, 5.15))
    title(fig, 0.015, 0.963, "A", "Command line with fresh and saved ontology caches")
    title(fig, 0.015, 0.425, "B", "Python APIs using the same propagated memberships")
    for j, method in enumerate(("elapsed_s", "peak_mib")):
        xlabel = ("Wall time (s)", "Peak RSS (MiB)")[j]
        for i, mode in enumerate(("cli", "api")):
            ax = axes[i, j]
            xpos = 0.155 if j == 0 else 0.601
            ax.set_position([xpos, (0.545, 0.108)[i], 0.367, (0.325, 0.224)[i]])
            if mode == "cli":
                labels = ["Small", "Medium", "Batch", "Branched", "Fly", "Plant"]
                variants = [("cold", "Fresh", BLUE, "o", 0.17), ("warm", "Saved", ROSE, "D", -0.17)]
            else:
                labels = ["Fly", "Plant"]
                variants = [
                    ("items", "gokit with members", BLUE, "o", 0.25),
                    ("counts", "gokit counts", GOLD, "s", 0),
                    ("goatools", "GOATOOLS", ROSE, "D", -0.25),
                ]
            y = np.arange(len(labels))[::-1]
            for pos, label in zip(y, labels, strict=True):
                for code, _desc, c, shape, off in variants:
                    subset = d.times[(d.times.case == label.lower()) & (d.times["mode"] == code)]
                    times = subset.sort_values("replicate")[method].to_numpy()
                    require(len(times) == d.values["reps"], "Missing repetitions")
                    yy = pos + off
                    offsets = np.array([0, -1, 1, -2, 2, -3, 3]) * (0.026 if i == 0 else 0.022)
                    ax.plot(
                        times,
                        yy + offsets,
                        ls="none",
                        marker=shape,
                        ms=3.4,
                        mew=0.65,
                        mec=c,
                        mfc=WHITE,
                        alpha=0.88,
                    )
                    q1, median, q3 = np.quantile(times, [0.25, 0.50, 0.75])
                    ax.plot([q1, q3], [yy, yy], lw=1.7, color=c, solid_capstyle="round")
                    ax.plot(median, yy, marker=shape, ms=4.6, mfc=c, mec=INK, mew=0.55)
            ax.set(
                ylim=(-0.51, len(labels) - 0.49),
                yticks=y,
                yticklabels=labels if j == 0 else [],
                xlabel=xlabel,
            )
            relevant = d.times[d.times["mode"].isin([v[0] for v in variants])]
            bound = 1.1 * relevant[method].max()
            if j == 0 and i == 0:
                ax.set_xscale("log")
                edge = max(bound, 8.5)
                tick = [t for t in (0.2, 0.5, 1, 2, 5, 10, 20, 50, 100) if t < edge]
                ax.set(xlim=(0.105, edge), xlabel="Wall time (s, log scale)")
                ax.set_xticks(tick, [str(t) for t in tick])
                ax.minorticks_off()
            elif j == 0:
                top = max(6, int(np.ceil(bound)))
                ax.set(xlim=(0, top), xticks=range(0, top + 1, int(np.ceil(top / 7))))
            elif i == 0:
                ax.set(xlim=(0, 210), xticks=range(0, 201, 50))
            else:
                ax.set(xlim=(0, 410), xticks=range(0, 401, 100))
            lo, hi = ax.get_xlim()
            require(relevant[method].between(lo, hi).all(), "Increase plot bounds")
            tidy(ax)
            if j == 0:
                fig.legend(
                    handles=[marker(c, shape, desc) for _, desc, c, shape, _ in variants],
                    ncol=len(variants),
                    loc="center",
                    bbox_to_anchor=(0.54, (0.91, 0.376)[i]),
                    handletextpad=0.5,
                    columnspacing=2,
                    handlelength=1.2,
                )
    save(fig, 3)


def graphical_abstract(d):
    """Show the single, verified substitution in the original two-list fly analysis."""
    v = d.values
    record = d.substitution
    n = v["higher_isa_n"]
    require(n == 250 and record["study"] == "higher" and record["species"] == "fly", "Fly list")
    require(record["removed"] != record["added"], "Exchange one gene")
    fig = plt.figure(figsize=(8, 4.65))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")

    def label(x, y, value, size, color=INK, weight="normal", align="center", **kwargs):
        ax.text(
            x, y, value, fontsize=size, ha=align, va="center", color=color, weight=weight, **kwargs
        )

    def rule(y, alpha=0.3):
        ax.plot([0.045, 0.955], [y, y], lw=0.8, color=GRAY, alpha=alpha)

    label(0.045, 0.938, "gokit v0.2.0", 13.5, BLUE, "bold", "left")
    label(0.955, 0.938, "Gene Ontology enrichment   /   GSE18508", 10.2, GRAY, align="right")
    rule(0.888)
    label(
        0.5,
        0.812,
        f"One gene changed. All {v['swap_rows']:,} rows stayed the same.",
        15.2,
        INK,
        "bold",
    )
    label(
        0.5,
        0.736,
        f"One unannotated gene replaced another in the higher-ranked list of {n} fly genes.",
        10.2,
    )
    xs = np.tile(np.linspace(-0.154, 0.154, 25), 10)
    ys = np.repeat(np.linspace(0.59, 0.395, 10), 25)
    for x, group, key, side, color, marker in (
        (0.254, "Original", "before", "removed", BLUE, "s"),
        (0.746, "Edited", "after", "added", ROSE, "D"),
    ):
        label(x, 0.652, f"{group} list", 11.2, color, "bold")
        ax.scatter(x + xs[:-1], ys[:-1], s=15, c=GRAY, alpha=0.33, edgecolors="none")
        ax.scatter(x + xs[-1], ys[-1], s=41, c=color, marker=marker, edgecolors="none")
        ax.scatter(x - 0.096, 0.336, s=36, c=color, marker=marker, edgecolors="none")
        label(x + 0.015, 0.336, record[side], 10.3, color, "bold", family="DejaVu Sans Mono")
        label(x, 0.240, record[key][:14], 10, color, "bold", family="DejaVu Sans Mono")
        label(x, 0.179, record["table_" + key][:14], 10, INK, "bold", family="DejaVu Sans Mono")
    ax.annotate(
        "",
        xy=(0.561, 0.495),
        xytext=(0.439, 0.495),
        arrowprops={"arrowstyle": "-|>", "lw": 1.3, "color": INK, "mutation_scale": 12},
    )
    rule(0.289)
    label(0.5, 0.24, "Study file", 9.6, GRAY)
    label(0.5, 0.179, "Results file", 9.6, GRAY)
    rule(0.135)
    label(
        0.5,
        0.087,
        "gokit flagged the changed study file when replaying the analysis.",
        11.0,
        BLUE,
        "bold",
    )
    label(
        0.5,
        0.036,
        "File identifiers are SHA-256 prefixes. Each symbol in a grid represents one gene.",
        8.1,
        GRAY,
    )
    path = FOLDER / "Graphical_abstract"
    for ext in (".pdf", ".svg", ".png"):
        fig.savefig(path.with_suffix(ext), dpi=400)
    svg = path.with_suffix(".svg")
    svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines()) + "\n")
    plt.close(fig)
    print(f"{path.stem} rendered with {FONT}")


def draw(data):
    replay(data)
    simulation(data)
    timing(data)
    graphical_abstract(data)
