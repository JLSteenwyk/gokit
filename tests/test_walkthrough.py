"""Executable contracts for the offline tutorial and repeated studies."""

import csv
import json
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

from gokit import __version__
from gokit.cli.main import main
from gokit.core.inputs import InputSettings, prepare_inputs
from gokit.core.stats import _exact

ROOT = Path(__file__).resolve().parents[1]
MINI = ROOT / "examples" / "mini"


def test_module_and_distribution_agree():
    out = subprocess.check_output([sys.executable, "-m", "gokit", "--version"], text=True)
    assert out.strip() == f"gokit {__version__}"
    assert version("gokit") == __version__
    assert f'version: "{__version__}"' in (ROOT / "CITATION.cff").read_text()


def test_tutorial_and_cached_tables(tmp_path):
    prepared = prepare_inputs(
        {
            "population": MINI / "population.txt",
            "association": MINI / "positive.tsv",
            "obo": MINI / "toy.obo",
            "study:a": MINI / "a.txt",
            "study:b": MINI / "b.txt",
        },
        InputSettings(relationships=("is_a", "part_of")),
        tmp_path,
    )
    assert prepared.diagnostics["population"]["annotated"] == 38
    assert prepared.diagnostics["association"]["aliases"] == 1
    _exact.cache_clear()
    before = _exact.cache_info()
    for i in range(4):
        for genes in prepared.studies.values():
            rows = prepared.runner.run_study(study_genes=genes, namespace_filter="all")
            assert len(rows) == 7
        if i == 0:
            first = _exact.cache_info()
    end = _exact.cache_info()
    assert first.misses > before.misses
    assert end.misses == first.misses
    assert end.hits - first.hits == 3 * 2 * 7
    assert end.maxsize is not None
    _exact.cache_clear()


def test_tutorial_comparisons(tmp_path, capsys):
    prefix = tmp_path / "batch"
    args = [
        "enrich",
        "--studies",
        str(MINI / "studies.tsv"),
        "--population",
        str(MINI / "population.txt"),
        "--assoc",
        str(MINI / "positive.tsv"),
        "--obo",
        str(MINI / "toy.obo"),
        "--relationships",
        "is_a,part_of",
        "--cache-dir",
        str(tmp_path),
        "--out",
        str(prefix),
        "--compare-terms",
        "--group-identical",
        "--compare-semantic",
        "--semantic-min-padjsig",
        "0.05",
    ]
    assert main(args) == 0
    capsys.readouterr()
    assert (
        main(
            [
                "explain",
                "--run",
                str(prefix),
                "--study-id",
                "set_a",
                "--go-id",
                "GO:9900001",
                "--json",
            ]
        )
        == 0
    )
    row = json.loads(capsys.readouterr().out)
    assert row["contingency_table"] == [[8, 0], [0, 32]]
    assert row["expected"] == 1.6 and row["fold_enrichment"] == 5
    assert row["family_size"] == 7 and round(row["p_adjusted"], 10) == 4.55e-8
    assert [g for g, ts in row["gene_sources"].items() if "GO:9900001" in ts] == ["g01"]
    with (prefix / "term_comparison.tsv").open() as f:
        comp = {r["GO"]: r for r in csv.DictReader(f, delimiter="\t")}
    assert comp["GO:9900003"]["study:set_a"] == "under"
    assert comp["GO:9900005"]["scope"] == "all"
    assert comp["GO:9900011"]["scope"] == "shared"
    with (prefix / "semantic_similarity.tsv").open() as f:
        sim = {r["study_id"]: r for r in csv.DictReader(f, delimiter="\t")}
    assert float(sim["set_a"]["set_b"]) == 0.2 and float(sim["set_b"]["mixed"]) == 1
