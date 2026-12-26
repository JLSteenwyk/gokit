from __future__ import annotations

from pathlib import Path

from gokit.report.figures import (
    build_similarity_edges,
    filter_rows,
    read_enrichment_tsv,
    read_similarity_matrix,
    resolve_output_path,
    summarize_direction_counts,
    top_rows,
)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_read_and_filter_rows(tmp_path: Path) -> None:
    tsv = tmp_path / "all_studies.tsv"
    _write(
        tsv,
        "\n".join(
            [
                "study_id\tGO\tNS\tdirection\tstudy_count\tstudy_n\tpop_count\tpop_n\tp_uncorrected\tp_adjusted",
                "study_a\tGO:0001\tBP\tover\t5\t10\t10\t100\t0.001\t0.01",
                "study_a\tGO:0002\tBP\tunder\t1\t10\t20\t100\t0.002\t0.02",
                "study_b\tGO:0003\tMF\tover\t3\t10\t30\t100\t0.01\t0.1",
                "",
            ]
        ),
    )

    rows = read_enrichment_tsv(tsv)
    assert len(rows) == 3
    bp_over = filter_rows(rows, namespace="BP", direction="over", study_id="study_a")
    assert len(bp_over) == 1
    assert bp_over[0].go_id == "GO:0001"


def test_summary_and_top_rows(tmp_path: Path) -> None:
    tsv = tmp_path / "goea.tsv"
    _write(
        tsv,
        "\n".join(
            [
                "GO\tNS\tdirection\tstudy_count\tstudy_n\tpop_count\tpop_n\tp_uncorrected\tp_adjusted",
                "GO:0001\tBP\tover\t5\t10\t10\t100\t0.001\t0.01",
                "GO:0002\tBP\tunder\t1\t10\t20\t100\t0.002\t0.02",
                "GO:0003\tMF\tover\t3\t10\t30\t100\t0.01\t0.1",
                "",
            ]
        ),
    )
    rows = read_enrichment_tsv(tsv)

    summary = summarize_direction_counts(rows, alpha=0.05)
    assert summary["BP"]["over"] == 1
    assert summary["BP"]["under"] == 1
    assert "MF" not in summary

    top = top_rows(rows, 2)
    assert len(top) == 2
    assert top[0].go_id == "GO:0001"


def test_resolve_output_path() -> None:
    assert resolve_output_path(Path("out/figure"), "png").as_posix().endswith("figure.png")
    assert resolve_output_path(Path("out/figure.svg"), "png").as_posix().endswith("figure.svg")


def test_read_similarity_matrix_and_edges(tmp_path: Path) -> None:
    matrix = tmp_path / "semantic_similarity.tsv"
    _write(
        matrix,
        "\n".join(
            [
                "study_id\tstudy_a\tstudy_b\tstudy_c",
                "study_a\t1.000000\t0.800000\t0.100000",
                "study_b\t0.800000\t1.000000\t0.300000",
                "study_c\t0.100000\t0.300000\t1.000000",
                "",
            ]
        ),
    )
    ids, pairwise = read_similarity_matrix(matrix)
    assert ids == ["study_a", "study_b", "study_c"]
    edges = build_similarity_edges(ids, pairwise, min_similarity=0.25, max_edges=10)
    assert len(edges) == 2
    assert (
        edges[0].study_a,
        edges[0].study_b,
        round(edges[0].score, 1),
    ) == ("study_a", "study_b", 0.8)


def test_network_preserves_scores_above_one(tmp_path: Path):
    from gokit.cli.main import main

    matrix = tmp_path / "matrix.tsv"
    _write(matrix, "study_id\tA\tB\nA\t5.4\t3.6\nB\t3.6\t4.4\n")
    path = tmp_path / "network.svg"
    args = ["plot", "--kind", "semantic-network", "--input", str(matrix), "--out", str(path)]
    assert main(args) == 0
    assert "3.60" in path.read_text()
    _write(matrix, "study_id\tA\tB\nA\t5.4\t3.6\nB\t0.2\t4.4\n")
    assert main(args) == 1


def test_reject_invalid_plot_data_and_filtering(tmp_path: Path):
    from gokit.cli.main import main

    path = tmp_path / "input.tsv"
    args = ["plot", "--input", str(path), "--out", str(tmp_path / "plot.svg")]
    for direction, p in [("missing", 0.1), ("over", 1.1), ("under", "NaN")]:
        _write(path, f"GO\tNS\tdirection\tp_adjusted\nGO:0000001\tBP\t{direction}\t{p}\n")
        assert main(args) == 1
    assert main([*args, "--kind", "study-heatmap", "--direction", "over"]) == 1
    assert main([*args, "--alpha", "NaN"]) == 1
    assert main([*args, "--max-edges", "0"]) == 1
