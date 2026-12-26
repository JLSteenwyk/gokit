"""enrich subcommand."""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from contextlib import ExitStack
from dataclasses import asdict
from math import isfinite
from pathlib import Path

from gokit.cli.common import parse_csv_list
from gokit.cli.inputs import parse_inputs, register_inputs, warn
from gokit.core.enrichment import TEST_DIRECTIONS, inference_labels
from gokit.core.inputs import PreparedRun, prepare_inputs
from gokit.core.manifest import build_input_files, default_manifest, write_manifest
from gokit.core.propagation import propagate_gene_to_go
from gokit.core.semantic import (
    StudyTermSet,
    pairwise_semantic_similarity,
    pairwise_semantic_summary,
)
from gokit.report.artifacts import OutputSet
from gokit.report.comparison import write_clusters, write_comparison, write_identical_groups
from gokit.report.parquet_writer import write_combined_parquet, write_results_parquet
from gokit.report.writers import (
    write_combined_jsonl,
    write_combined_tsv,
    write_grouped_summary_batch,
    write_grouped_summary_single,
    write_jsonl,
    write_semantic_pair_summary,
    write_similarity_matrix,
    write_similarity_top_pairs,
    write_tsv,
)


def register_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("enrich", help="Run GO enrichment analysis")
    register_inputs(parser)
    parser.add_argument(
        "--method",
        default="fdr_bh",
        choices=["fdr_bh", "fdr_by", "bonferroni", "holm", "none"],
        help="Multiple-testing correction method",
    )
    parser.add_argument(
        "--test-direction",
        default="both",
        choices=TEST_DIRECTIONS,
        help=(
            "Fisher alternative: both (default) or two-sided uses probability ordering. "
            "Use over or under for a prespecified tail. Legacy modes reproduce old policies."
        ),
    )
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--fdr-resamples", type=int, default=0)
    parser.add_argument("--go-doi", help="Release DOI supplied by the data provider")
    parser.add_argument("--association-version", help="Release identifier for the association data")
    parser.add_argument("--store-items", default="auto", choices=["auto", "always", "never"])
    parser.add_argument("--out", required=True, help="Output prefix path")
    parser.add_argument("--out-formats", default="tsv,jsonl", help="Comma-separated output formats")
    parser.add_argument(
        "--compare-terms",
        action="store_true",
        help="Write a descriptive direction matrix for significant terms, batch only",
    )
    parser.add_argument(
        "--group-identical",
        action="store_true",
        help="Group terms with exactly matching population membership for display",
    )
    parser.add_argument(
        "--compare-semantic",
        action="store_true",
        help="In batch mode, compute ontology-aware pairwise similarity between enriched term sets",
    )
    parser.add_argument(
        "--cluster-studies",
        action="store_true",
        help="Write average-linkage merges for nonempty profiles with --compare-semantic",
    )
    parser.add_argument(
        "--semantic-direction",
        choices=["over", "under"],
        help="Effect direction for similarity (default over, under for under tests)",
    )
    parser.add_argument(
        "--semantic-metric",
        default="jaccard",
        choices=["jaccard", "resnik", "lin", "wang"],
        help="Semantic metric for --compare-semantic",
    )
    parser.add_argument(
        "--semantic-top-k",
        type=int,
        default=5,
        help="Top contributing GO term pairs to emit per study pair",
    )
    parser.add_argument(
        "--semantic-min-padjsig",
        type=float,
        default=None,
        help="Only include enriched terms with p_adjusted <= threshold in semantic comparison",
    )
    parser.add_argument(
        "--semantic-namespace",
        default="all",
        choices=["BP", "MF", "CC", "all"],
        help="Namespace filter applied before semantic comparison",
    )
    parser.add_argument("--manifest", default="", help="Optional manifest output path")
    parser.add_argument(
        "--emit-plots",
        default="",
        help=(
            "Comma-separated plot kinds to emit after enrichment "
            "(term-bar,direction-summary,semantic-network,study-heatmap)"
        ),
    )
    parser.add_argument(
        "--plot-dir",
        default="",
        help="Optional output directory for emitted plots",
    )
    parser.add_argument("--plot-format", default="png", choices=["png", "svg", "pdf"])
    parser.add_argument("--plot-top-n", type=int, default=20)
    parser.add_argument("--plot-alpha", type=float, help="Plot threshold (default: --alpha)")
    parser.add_argument("--plot-min-similarity", type=float, default=0.2)
    parser.add_argument("--plot-max-edges", type=int, default=100)
    parser.add_argument("--dry-run", action="store_true", help="Validate and emit manifest only")
    parser.set_defaults(func=run)


def _check_options(args):
    formats = list(dict.fromkeys(parse_csv_list(args.out_formats)))
    plots = list(dict.fromkeys(parse_csv_list(args.emit_plots)))
    if not formats or set(formats) - {"tsv", "jsonl", "parquet"}:
        raise ValueError("Select output formats from tsv,jsonl,parquet")
    if set(plots) - {"term-bar", "direction-summary", "semantic-network", "study-heatmap"}:
        raise ValueError("Unsupported plot kind")
    if args.semantic_direction is None:
        args.semantic_direction = "under" if args.test_direction == "under" else "over"
    if (args.compare_terms or "study-heatmap" in plots) and not args.studies:
        raise ValueError("Term comparison and study-heatmap require --studies")
    if args.compare_semantic and not args.studies:
        raise ValueError("--compare-semantic requires --studies")
    if args.cluster_studies and not args.compare_semantic:
        raise ValueError("--cluster-studies requires --compare-semantic")
    if args.cluster_studies and args.semantic_metric == "resnik":
        raise ValueError("--cluster-studies requires bounded similarity. Use jaccard, lin or wang")
    if "semantic-network" in plots and not args.compare_semantic:
        raise ValueError("semantic-network requires --compare-semantic")
    if args.fdr_resamples:
        raise ValueError("Resampling is unavailable. Use --method for analytic correction.")
    if args.semantic_top_k < 0 or args.plot_top_n < 1 or args.plot_max_edges < 1:
        raise ValueError("Check --semantic-top-k, --plot-top-n and --plot-max-edges")
    if not isfinite(args.plot_min_similarity) or args.plot_min_similarity < 0:
        raise ValueError("Similarity thresholds must be finite and nonnegative")
    if args.plot_alpha is None:
        args.plot_alpha = args.alpha
    for value in (args.alpha, args.plot_alpha, args.semantic_min_padjsig):
        if value is not None and not 0 <= value <= 1:
            raise ValueError("Significance thresholds must lie in [0, 1]")
    if args.test_direction in {"legacy", "legacy-over"}:
        print(
            "WARNING: legacy inference for historical comparisons only. "
            "Use both, over or under for new analyses.",
            file=sys.stderr,
        )
    return formats, plots


def _tables(outputs, prefix, grouped, formats, args):
    legacy = args.test_direction.startswith("legacy")
    combined = []
    for sid, rows in grouped.items():
        sub = prefix / "studies" / sid if args.studies else prefix
        label = f"study:{sid}" if args.studies else "results"
        if "tsv" in formats:
            write_tsv(outputs.path(label + ":tsv", Path(f"{sub}.tsv")), rows, legacy=legacy)
            write_grouped_summary_single(
                outputs.path(label + ":summary", Path(f"{sub}.summary.tsv")), rows, args.alpha
            )
        if "jsonl" in formats:
            write_jsonl(outputs.path(label + ":jsonl", Path(f"{sub}.jsonl")), rows)
        if "parquet" in formats:
            write_results_parquet(outputs.path(label + ":parquet", Path(f"{sub}.parquet")), rows)
        if args.studies:
            combined.extend((sid, row) for row in rows)
    if not args.studies:
        return
    if "tsv" in formats:
        write_combined_tsv(
            outputs.path("results:tsv", prefix / "all_studies.tsv"), combined, legacy=legacy
        )
        write_grouped_summary_batch(
            outputs.path("results:summary", prefix / "grouped_summary.tsv"), combined, args.alpha
        )
    if "jsonl" in formats:
        write_combined_jsonl(outputs.path("results:jsonl", prefix / "all_studies.jsonl"), combined)
    if "parquet" in formats:
        write_combined_parquet(
            outputs.path("results:parquet", prefix / "all_studies.parquet"), combined
        )


def _semantic(outputs, prefix, grouped, prepared: PreparedRun, args):
    sets = []
    for sid, rows in grouped.items():
        selected = {
            r.go_id
            for r in rows
            if r.direction == args.semantic_direction
            and (args.semantic_namespace == "all" or r.namespace == args.semantic_namespace)
            and (args.semantic_min_padjsig is None or r.p_adjusted <= args.semantic_min_padjsig)
        }
        sets.append(StudyTermSet(sid, selected))

    def cluster(scores):
        if args.cluster_studies:
            if sum(bool(s.go_ids) for s in sets) < 2:
                print(
                    "WARNING: fewer than two nonempty studies, no clustering merges",
                    file=sys.stderr,
                )
            write_clusters(outputs.path("clusters", prefix / "study_clusters.tsv"), sets, scores)

    if not any(s.go_ids for s in sets):
        cluster({})
        print("WARNING: no terms remain after semantic filtering", file=sys.stderr)
        return {}
    if not all(s.go_ids for s in sets):
        print("WARNING: comparison includes empty term sets", file=sys.stderr)
    graph = prepared.graph
    corpus = prepared.runner.go_to_pop_count
    if args.no_propagate_counts and args.semantic_metric in {"resnik", "lin"}:
        # Keep information content monotone even for direct-only enrichment.
        corpus = Counter()
        for terms in propagate_gene_to_go(prepared.direct, graph.go_to_ancestors).values():
            corpus.update(terms)
    pairwise, pairs = pairwise_semantic_similarity(
        sets,
        graph.go_to_ancestors,
        metric=args.semantic_metric,
        go_to_pop_count=corpus,
        part_of=graph.part_of,
        pop_n=len(prepared.runner.population_genes),
        go_to_parents=graph.go_to_parents,
        top_k=args.semantic_top_k,
    )
    summary = pairwise_semantic_summary(sets, graph.go_to_ancestors, pairwise)
    cluster(pairwise)
    legacy = args.test_direction.startswith("legacy") and not args.cluster_studies
    ids = list(grouped)
    write_similarity_matrix(
        outputs.path("similarity", prefix / "semantic_similarity.tsv"), ids, pairwise, legacy=legacy
    )
    write_similarity_top_pairs(
        outputs.path("term_pairs", prefix / "semantic_top_pairs.tsv"), pairs, ids, legacy=legacy
    )
    write_semantic_pair_summary(
        outputs.path("pairs", prefix / "semantic_pair_summary.tsv"), summary, legacy=legacy
    )
    return pairwise


def _plots(outputs, prefix, grouped, pairwise, plots, args):
    from gokit.report.figures import (
        PlotRow,
        build_similarity_edges,
        render_direction_summary,
        render_semantic_network,
        render_study_heatmap,
        render_term_bar,
    )

    base = prefix if args.studies else prefix.parent
    directory = Path(args.plot_dir) if args.plot_dir else base / "figures"
    all_rows = []
    for name, rows in grouped.items():
        if not rows:
            continue
        data = [
            PlotRow(row.go_id, row.namespace, row.direction, row.p_adjusted, name) for row in rows
        ]
        if "study-heatmap" in plots:
            all_rows.extend(data)
        stem = name if args.studies else prefix.name
        if "term-bar" in plots:
            render_term_bar(
                data,
                out=outputs.path(f"bar:{name}", directory / f"{stem}.term_bar.{args.plot_format}"),
                top_n=args.plot_top_n,
            )
        if "direction-summary" in plots:
            if not any(r.direction != "equal" and r.p_adjusted <= args.plot_alpha for r in data):
                print(f"WARNING: no significant directional terms for {name}", file=sys.stderr)
                continue
            render_direction_summary(
                data,
                out=outputs.path(
                    f"direction:{name}", directory / f"{stem}.direction_summary.{args.plot_format}"
                ),
                alpha=args.plot_alpha,
            )
    if "study-heatmap" in plots:
        if len({r.study_id for r in all_rows}) >= 2 and any(
            r.direction != "equal" and r.p_adjusted <= args.plot_alpha for r in all_rows
        ):
            render_study_heatmap(
                all_rows,
                out=outputs.path("heatmap", directory / f"study_heatmap.{args.plot_format}"),
                top_n=args.plot_top_n,
                alpha=args.plot_alpha,
            )
        else:
            print("WARNING: insufficient studies or significant terms for heatmap", file=sys.stderr)
    if "semantic-network" in plots:
        ids = list(grouped)
        if not pairwise or not build_similarity_edges(
            ids, pairwise, min_similarity=args.plot_min_similarity, max_edges=args.plot_max_edges
        ):
            print("WARNING: no semantic edges to plot", file=sys.stderr)
            return
        render_semantic_network(
            ids,
            pairwise,
            out=outputs.path("network", directory / f"semantic_network.{args.plot_format}"),
            min_similarity=args.plot_min_similarity,
            max_edges=args.plot_max_edges,
        )


def run(args: argparse.Namespace) -> int:
    formats, plots = _check_options(args)
    prefix = Path(args.out)
    manifest_path = Path(args.manifest or f"{prefix}.manifest.json")
    files, settings = parse_inputs(args)
    records = build_input_files(files.items(), base=manifest_path.parent)
    prepared = prepare_inputs(files, settings, Path(args.cache_dir))
    warn(prepared.diagnostics)
    alternative, family = inference_labels(args.test_direction)
    manifest = default_manifest(
        command="gokit enrich",
        seed=args.seed,
        alpha=args.alpha,
        method=args.method,
        namespace=args.namespace,
        relationships=list(settings.relationships),
        out_formats=formats,
        input_files=records,
        notes="",
    )
    manifest.dry_run = args.dry_run
    manifest.argv = args.argv
    manifest.diagnostics = prepared.diagnostics
    manifest.ontology = {**asdict(prepared.graph.meta), "doi": args.go_doi}
    manifest.settings = {
        "inputs": asdict(settings),
        "id_mode": prepared.id_mode,
        "format": prepared.diagnostics["association"]["format"],
        "association_version": args.association_version,
        "test_direction": args.test_direction,
        "alternative": alternative,
        "family": family,
        "store_items": args.store_items,
        "semantic": {
            "enabled": args.compare_semantic,
            "clustering": "average_linkage" if args.cluster_studies else None,
            "direction": args.semantic_direction,
            "metric": args.semantic_metric,
            "namespace": args.semantic_namespace,
            "top_k": args.semantic_top_k,
            "max_adjusted_p": args.semantic_min_padjsig,
        },
        "plots": plots,
        "plot_alpha": args.plot_alpha,
        "plot_format": args.plot_format,
        "plot_top_n": args.plot_top_n,
        "plot_min_similarity": args.plot_min_similarity,
        "plot_max_edges": args.plot_max_edges,
        "network_layout_seed": 13 if "semantic-network" in plots else None,
        "compare_terms": args.compare_terms,
        "group_identical": args.group_identical,
    }
    with ExitStack() as stack:
        outputs = OutputSet(stack, list(files.values()), manifest_path)
        if not args.dry_run:
            grouped = {
                name: prepared.runner.run_study(
                    study_genes=genes,
                    namespace_filter=args.namespace,
                    method=args.method,
                    test_direction=args.test_direction,
                    store_items=args.store_items == "always",
                )
                for name, genes in prepared.studies.items()
            }
            manifest.family_sizes = {k: len(v) for k, v in grouped.items()}
            manifest.notes = f"Computed {sum(manifest.family_sizes.values())} GO rows."
            underflow = sum(row.p_uncorrected == 0 for rows in grouped.values() for row in rows)
            if underflow:
                message = f"{underflow} probabilities below binary64 range reported as zero."
                print(f"WARNING: {message}", file=sys.stderr)
                manifest.notes += " " + message
            _tables(outputs, prefix, grouped, formats, args)
            if args.compare_terms:
                write_comparison(
                    outputs.path("comparison", prefix / "term_comparison.tsv"),
                    grouped,
                    prepared.graph.names,
                    args.alpha,
                )
            if args.group_identical:
                groups_path = (
                    prefix / "term_groups.tsv"
                    if args.studies
                    else Path(f"{prefix}.term_groups.tsv")
                )
                write_identical_groups(outputs.path("groups", groups_path), grouped, prepared)
            scores = (
                _semantic(outputs, prefix, grouped, prepared, args) if args.compare_semantic else {}
            )
            if plots:
                _plots(outputs, prefix, grouped, scores, plots, args)
            outputs.install()
            manifest.outputs = build_input_files(
                outputs.destinations.items(), base=manifest_path.parent
            )
        else:
            manifest.notes = "Dry-run validation completed."
    write_manifest(manifest_path, manifest)
    print(f"{manifest.notes} Manifest written: {manifest_path}")
    return 0
