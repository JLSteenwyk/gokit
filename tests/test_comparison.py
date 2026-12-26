import csv
import json
from pathlib import Path

import pytest

from gokit.cli.main import main


def make_run(tmp_path: Path):
    # The parent and first child have identical membership. A second child differs.
    files = {
        "study_a": "A\nB\nC\nD\n",
        "study_b": "E\nF\nG\nH\n",
        "study_c": "A\nB\nE\nF\n",
        "pop": "\n".join("ABCDEFGH"),
        "list": "a\tstudy_a\nb\tstudy_b\nc\tstudy_c\n",
        "assoc": "".join(f"{gene} GO:0000002\n" for gene in "ABCD") + "A GO:0000003\n",
        "go": "[Term]\nid: GO:0000001\nnamespace: biological_process\n\n"
        "[Term]\nid: GO:0000002\nnamespace: biological_process\nis_a: GO:0000001\n\n"
        "[Term]\nid: GO:0000003\nnamespace: molecular_function\n",
    }
    for key, data in files.items():
        (tmp_path / key).write_text(data)
    return [
        "enrich",
        "--studies",
        str(tmp_path / "list"),
        "--population",
        str(tmp_path / "pop"),
        "--assoc",
        str(tmp_path / "assoc"),
        "--obo",
        str(tmp_path / "go"),
        "--out",
        str(tmp_path / "run"),
        "--compare-terms",
        "--group-identical",
    ]


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def test_descriptive_matrix_and_equivalent_terms(tmp_path):
    args = make_run(tmp_path)
    assert main(args) == 0
    root = tmp_path / "run"
    matrix = read(root / "term_comparison.tsv")
    assert len(matrix) == 2
    for row in matrix:
        assert row["study:a"] == "over" and row["study:b"] == "under"
        assert row["study:c"] == "." and row["scope"] == "shared" and row["n_significant"] == "2"
    groups = read(root / "term_groups.tsv")
    assert len(groups) == 3 and len({r["representative"] for r in groups}) == 2
    assert [r["GO"] for r in groups if r["representative"] == "GO:0000002"] == [
        "GO:0000001",
        "GO:0000002",
    ]
    assert len(read(root / "all_studies.tsv")) == 9
    assert json.loads((tmp_path / "run.manifest.json").read_text())["family_sizes"] == {
        "a": 3,
        "b": 3,
        "c": 3,
    }
    assert main([*args, "--test-direction", "over"]) == 0
    assert all(r["scope"] == "unique" for r in read(root / "term_comparison.tsv"))


@pytest.mark.parametrize("kind", ["svg", "png", "pdf"])
def test_heatmap_and_automatic_plot(tmp_path, kind):
    args = make_run(tmp_path)
    assert main([*args, "--emit-plots", "study-heatmap", "--plot-format", kind]) == 0
    path = tmp_path / "run" / "figures" / f"study_heatmap.{kind}"
    assert path.stat().st_size > 1500
    assert (
        main(
            [
                "plot",
                "--kind",
                "study-heatmap",
                "--input",
                str(tmp_path / "run/all_studies.tsv"),
                "--out",
                str(tmp_path / "figure.svg"),
            ]
        )
        == 0
    )
    assert "GO:0000001" in (tmp_path / "figure.svg").read_text()


def test_no_significant_terms_preserves_tables(tmp_path):
    args = make_run(tmp_path)
    assert (
        main(
            [
                *args,
                "--alpha",
                "0",
                "--plot-alpha",
                "0",
                "--emit-plots",
                "study-heatmap,direction-summary",
            ]
        )
        == 0
    )
    assert read(tmp_path / "run/term_comparison.tsv") == []
    assert not (tmp_path / "run/figures/study_heatmap.png").exists()
