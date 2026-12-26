"""Figure generation helpers for enrichment outputs."""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path


@dataclass
class PlotRow:
    go_id: str
    namespace: str
    direction: str
    p_adjusted: float
    study_id: str | None = None


@dataclass
class SemanticEdge:
    study_a: str
    study_b: str
    score: float


def _pick(row: dict[str, str], *keys: str) -> str:
    for key in keys:
        if key in row and row[key] is not None:
            return str(row[key]).strip()
    return ""


def read_enrichment_tsv(path: Path) -> list[PlotRow]:
    rows: list[PlotRow] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        for raw in reader:
            go_id = _pick(raw, "GO", "go_id")
            namespace = _pick(raw, "NS", "namespace")
            if not go_id or not namespace:
                continue
            direction = _pick(raw, "direction") or "over"
            p_adj_raw = _pick(raw, "p_adjusted")
            if not p_adj_raw:
                continue
            if direction not in {"over", "under", "equal"} or not 0 <= float(p_adj_raw) <= 1:
                raise ValueError(f"Invalid direction or adjusted probability for {go_id}")
            rows.append(
                PlotRow(
                    go_id=go_id,
                    namespace=namespace,
                    direction=direction,
                    p_adjusted=float(p_adj_raw),
                    study_id=_pick(raw, "study_id") or None,
                )
            )
    return rows


def read_similarity_matrix(path: Path) -> tuple[list[str], dict[tuple[str, str], float]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle, delimiter="\t")
        header = next(reader, [])
        if len(header) < 2 or header[0] != "study_id":
            raise ValueError("Similarity matrix must start with 'study_id' header.")
        ids = [x.strip() for x in header[1:]]
        if not all(ids) or len(ids) != len(set(ids)):
            raise ValueError("Similarity matrix needs unique column IDs")
        pairwise: dict[tuple[str, str], float] = {}
        seen = set()
        for row in reader:
            if not row:
                continue
            key = row[0].strip()
            if key in seen or key not in ids or len(row) != len(header):
                raise ValueError("Bad similarity matrix row")
            seen.add(key)
            for col, raw in zip(ids, row[1:], strict=True):
                value = float(raw)
                if not math.isfinite(value) or value < 0:
                    raise ValueError("Similarity must be finite and nonnegative")
                if pairwise.get((col, key), value) != value:
                    raise ValueError("Expected a symmetric similarity matrix")
                pairwise[key, col] = value
        if len(seen) != len(ids):
            raise ValueError("Incomplete similarity matrix")
        return ids, pairwise


def build_similarity_edges(
    ids: list[str],
    pairwise: dict[tuple[str, str], float],
    *,
    min_similarity: float = 0.2,
    max_edges: int = 100,
) -> list[SemanticEdge]:
    edges: list[SemanticEdge] = []
    for i, a in enumerate(ids):
        for j, b in enumerate(ids):
            if j <= i:
                continue
            score = pairwise.get((a, b), pairwise.get((b, a), 0.0))
            if score >= min_similarity:
                edges.append(SemanticEdge(study_a=a, study_b=b, score=score))
    edges.sort(key=lambda e: (-e.score, e.study_a, e.study_b))
    return edges[: max(1, max_edges)]


def filter_rows(
    rows: list[PlotRow],
    *,
    namespace: str = "all",
    direction: str = "both",
    study_id: str = "",
) -> list[PlotRow]:
    out = rows
    if namespace != "all":
        out = [r for r in out if r.namespace == namespace]
    if direction != "both":
        out = [r for r in out if r.direction == direction]
    if study_id:
        out = [r for r in out if r.study_id == study_id]
    return out


def score_row(row: PlotRow) -> float:
    p = min(max(row.p_adjusted, 1e-300), 1.0)
    return -math.log10(p)


def top_rows(rows: list[PlotRow], top_n: int) -> list[PlotRow]:
    return sorted(rows, key=lambda r: (-score_row(r), r.go_id))[: max(1, top_n)]


def summarize_direction_counts(
    rows: list[PlotRow],
    *,
    alpha: float = 0.05,
) -> dict[str, dict[str, int]]:
    summary: dict[str, dict[str, int]] = {}
    for row in rows:
        if row.p_adjusted > alpha:
            continue
        ns = row.namespace
        if row.direction not in {"over", "under"}:
            continue
        direction = row.direction
        bucket = summary.setdefault(ns, {"over": 0, "under": 0})
        bucket[direction] += 1
    return summary


def resolve_output_path(out: Path, image_format: str) -> Path:
    if out.suffix.lower() in {".png", ".svg", ".pdf"}:
        return out
    return out.with_suffix(f".{image_format}")


def _require_matplotlib():
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from pypubfigs import theme_simple

        theme_simple()
        plt.rcParams.update(
            {
                "font.family": "DejaVu Sans",
                "font.sans-serif": ["DejaVu Sans"],
                "pdf.fonttype": 42,
                "svg.fonttype": "none",
            }
        )
    except Exception as exc:  # pragma: no cover - environment dependent
        raise RuntimeError("Figure generation requires matplotlib to be installed.") from exc
    return plt


def _require_networkx():
    try:
        import networkx as nx
    except Exception as exc:  # pragma: no cover - environment dependent
        raise RuntimeError("Semantic network plotting requires networkx to be installed.") from exc
    return nx


def _colors() -> dict[str, str]:
    from pypubfigs import friendly_pal

    over, under, _ = friendly_pal("contrast_three")
    text = friendly_pal("wong_eight")[-1]
    return {
        "bg": "white",
        "panel": "white",
        "grid": text,
        "text": text,
        "title": text,
        "label": text,
        "over": over,
        "under": under,
        "equal": friendly_pal("cividis_eight")[3],
    }


def _style_axes(ax, *, title: str, subtitle: str = "") -> None:
    c = _colors()
    fig = ax.figure
    fig.patch.set_facecolor(c["bg"])
    ax.set_facecolor(c["panel"])
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.grid(axis="x", color=c["grid"], linewidth=0.6, alpha=0.1)
    ax.set_axisbelow(True)
    ax.tick_params(colors=c["text"], labelsize=10)

    if subtitle:
        ax.set_title(
            f"{title}\n{subtitle}",
            loc="left",
            fontsize=15,
            fontweight="bold",
            color=c["title"],
            pad=12,
        )
    else:
        ax.set_title(
            title,
            loc="left",
            fontsize=15,
            fontweight="bold",
            color=c["title"],
            pad=10,
        )


def render_term_bar(
    rows: list[PlotRow],
    *,
    out: Path,
    top_n: int = 20,
    title: str = "",
) -> None:
    chosen = top_rows(rows, top_n)
    if not chosen:
        raise ValueError("No rows available to plot.")

    plt = _require_matplotlib()
    c = _colors()
    batch = len({r.study_id for r in rows}) > 1
    labels = [(f"{r.study_id} · " if batch else "") + f"{r.go_id} ({r.namespace})" for r in chosen]
    values = [score_row(r) for r in chosen]
    colors = [c[r.direction] for r in chosen]

    fig_h = max(4.0, min(12.0, 1.8 + 0.35 * len(chosen)))
    fig, ax = plt.subplots(figsize=(10, fig_h))
    y = list(range(len(chosen)))
    bars = ax.barh(y, values, color=colors)
    for bar, row in zip(bars, chosen, strict=True):
        if row.direction == "under":
            bar.set_hatch("//")
    ax.set_xlim(0, max(1.0, max(values) * 1.2))
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlabel("−log₁₀(adjusted p)", color=c["text"], fontsize=11, fontweight="bold")
    ax.set_ylabel("GO term", color=c["text"], fontsize=11, fontweight="bold")
    _style_axes(
        ax,
        title=title or "Top GO Signals",
        subtitle="Terms ranked by adjusted p-value",
    )

    for yi, val in enumerate(values):
        ax.text(val + 0.03, yi, f"{val:.2f}", va="center", ha="left", fontsize=9, color=c["label"])
    from matplotlib.patches import Patch

    handles = [
        Patch(color=c["over"], label="Overrepresented"),
        Patch(color=c["under"], label="Underrepresented", hatch="//"),
    ]
    if any(r.direction == "equal" for r in chosen):
        handles.append(Patch(color=c["equal"], label="Equal to expectation"))
    ax.legend(
        handles=handles,
        frameon=False,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.14),
        ncol=len(handles),
        fontsize=9,
    )
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=320, bbox_inches="tight")
    plt.close(fig)


def render_semantic_network(
    ids: list[str],
    pairwise: dict[tuple[str, str], float],
    *,
    out: Path,
    min_similarity: float = 0.2,
    max_edges: int = 100,
    title: str = "",
) -> None:
    if len(ids) < 2:
        raise ValueError("Need at least two studies for semantic network plotting.")

    edges = build_similarity_edges(
        ids,
        pairwise,
        min_similarity=min_similarity,
        max_edges=max_edges,
    )
    if not edges:
        raise ValueError("No semantic edges passed the selected similarity threshold.")

    plt = _require_matplotlib()
    nx = _require_networkx()
    c = _colors()

    graph = nx.Graph()
    graph.add_nodes_from(ids)
    for edge in edges:
        graph.add_edge(edge.study_a, edge.study_b, weight=edge.score)

    pos = nx.spring_layout(graph, weight="weight", seed=13)
    # Resnik scores can exceed one. Scale appearance only and label raw weights.
    scale = max(1.0, max(edge.score for edge in edges))
    node_sizes: list[float] = []
    for node in graph.nodes:
        weights = [graph[node][nbr]["weight"] for nbr in graph.neighbors(node)]
        mean_w = (sum(weights) / len(weights)) if weights else 0.0
        node_sizes.append(900 + 2400 * mean_w / scale)

    edge_widths = [1.0 + 5.0 * graph[u][v]["weight"] / scale for u, v in graph.edges]
    edge_alpha = [0.25 + 0.6 * graph[u][v]["weight"] / scale for u, v in graph.edges]

    fig, ax = plt.subplots(figsize=(9, 7))
    fig.patch.set_facecolor(c["bg"])
    ax.set_facecolor(c["panel"])
    ax.axis("off")
    _style_axes(
        ax,
        title=title or "Semantic Similarity Network",
        subtitle=f"Edges: similarity >= {min_similarity} (top {max_edges})",
    )
    ax.grid(False)

    for (u, v), w, a in zip(graph.edges, edge_widths, edge_alpha, strict=False):
        nx.draw_networkx_edges(
            graph,
            pos,
            edgelist=[(u, v)],
            width=w,
            alpha=min(max(a, 0.0), 1.0),
            edge_color=c["over"],
            ax=ax,
        )
    if len(edges) <= 12:
        nx.draw_networkx_edge_labels(
            graph,
            pos,
            edge_labels={(u, v): f"{d['weight']:.2f}" for u, v, d in graph.edges(data=True)},
            font_size=9,
            rotate=False,
            ax=ax,
        )
    nx.draw_networkx_nodes(
        graph,
        pos,
        node_size=node_sizes,
        node_color=c["panel"],
        edgecolors=c["under"],
        linewidths=1.8,
        ax=ax,
    )
    nx.draw_networkx_labels(graph, pos, font_size=10, font_color=c["title"], ax=ax)

    out.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out, dpi=320, bbox_inches="tight")
    plt.close(fig)


def render_direction_summary(
    rows: list[PlotRow],
    *,
    out: Path,
    alpha: float = 0.05,
    title: str = "",
) -> None:
    summary = summarize_direction_counts(rows, alpha=alpha)
    if not summary:
        raise ValueError("No significant terms found for direction summary.")

    plt = _require_matplotlib()
    c = _colors()
    namespaces = sorted(summary)
    over = [summary[ns]["over"] for ns in namespaces]
    under = [summary[ns]["under"] for ns in namespaces]
    x = list(range(len(namespaces)))
    width = 0.35

    fig, ax = plt.subplots(figsize=(8, 5))
    over_bars = ax.bar(
        [i - width / 2 for i in x],
        over,
        width=width,
        label="over",
        color=c["over"],
    )
    under_bars = ax.bar(
        [i + width / 2 for i in x],
        under,
        width=width,
        label="under",
        hatch="//",
        color=c["under"],
    )
    ax.set_xticks(x)
    ax.set_xticklabels(namespaces)
    ax.set_ylabel(
        f"Selected rows (adjusted p ≤ {alpha:g})",
        color=c["text"],
        fontsize=11,
        fontweight="bold",
    )
    ax.set_xlabel("Namespace", color=c["text"], fontsize=11, fontweight="bold")
    _style_axes(
        ax,
        title=title or "Directional GO Summary",
        subtitle="Significant term counts by namespace and direction",
    )
    ax.set_ylim(0, max(max(over), max(under)) * 1.25)
    ax.legend(frameon=False, loc="upper right", fontsize=10)

    for bar in list(over_bars) + list(under_bars):
        h = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            h + 0.05,
            f"{int(h)}",
            ha="center",
            va="bottom",
            fontsize=9,
            color=c["label"],
        )
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=320, bbox_inches="tight")
    plt.close(fig)


def render_study_heatmap(
    rows: list[PlotRow], *, out: Path, top_n: int = 20, alpha: float = 0.05, title: str = ""
) -> None:
    """Rank terms by minimum adjusted p. Signs and intensity encode direction and p."""
    from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

    ids = list(dict.fromkeys(r.study_id for r in rows))
    if len(ids) < 2 or None in ids:
        raise ValueError("study-heatmap requires at least two distinct study IDs")
    by_key = {(r.go_id, r.study_id): r for r in rows}
    if len(by_key) != len(rows):
        raise ValueError("Duplicate term and study in heatmap input")
    selected = [r for r in rows if r.direction != "equal" and r.p_adjusted <= alpha]
    terms = list(dict.fromkeys(r.go_id for r in top_rows(selected, len(selected))))[:top_n]
    if not terms:
        raise ValueError("No significant terms in this comparison")
    plt = _require_matplotlib()
    c = _colors()
    values = []
    labels = []
    for term in terms:
        line = []
        symbols = []
        for sid in ids:
            row = by_key.get((term, sid))
            if row is None or row.direction == "equal" or row.p_adjusted > alpha:
                line.append(0.0)
                symbols.append("NA" if row is None else "·")
            else:
                over = row.direction == "over"
                line.append(score_row(row) * (1 if over else -1))
                symbols.append("+" if over else "−")
        values.append(line)
        labels.append(symbols)
    cap = max(1.0, max(abs(x) for row in values for x in row))
    cmap = LinearSegmentedColormap.from_list("direction", [c["under"], "white", c["over"]])
    fig, ax = plt.subplots(
        figsize=(max(5.8, 0.6 * len(ids) + 3), max(3.2, len(terms) * 0.32 + 2.3)),
        layout="constrained",
    )
    im = ax.imshow(
        values,
        cmap=cmap,
        norm=TwoSlopeNorm(vmin=-cap, vcenter=0, vmax=cap),
        aspect="auto",
        interpolation="nearest",
    )
    rotate = max(map(len, ids)) > 8 or len(ids) > 5
    ax.set_xticks(
        range(len(ids)),
        ids,
        rotation=35 if rotate else 0,
        ha="right" if rotate else "center",
        fontsize=9,
    )
    ax.set_yticks(range(len(terms)), terms, fontsize=9)
    ax.grid(False)
    ax.set_xticks([i - 0.5 for i in range(1, len(ids))], minor=True)
    ax.set_yticks([i - 0.5 for i in range(1, len(terms))], minor=True)
    ax.tick_params(which="minor", length=0)
    ax.grid(which="minor", linewidth=1.0, color="white")
    for y, symbols in enumerate(labels):
        for x, symbol in enumerate(symbols):
            bg = im.cmap(im.norm(values[y][x]))
            dark = (0.2126 * bg[0] + 0.7152 * bg[1] + 0.0722 * bg[2]) < 0.53
            ax.text(
                x,
                y,
                symbol,
                color="white" if dark else c["text"],
                fontsize=10,
                fontweight="bold",
                ha="center",
                va="center",
            )
    ax.set_title(
        (title or "Enrichment by study") + f"  (adjusted p ≤ {alpha:g})",
        loc="left",
        fontsize=11,
        pad=10,
    )
    ax.set_xlabel("+ over    − under    · not selected    NA untested", fontsize=8)
    bar = fig.colorbar(im, ax=ax, shrink=0.85, pad=0.04)
    bar.set_label("Signed −log₁₀(adjusted p)", fontsize=9)
    bar.ax.tick_params(labelsize=8)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=320, bbox_inches="tight")
    plt.close(fig)
