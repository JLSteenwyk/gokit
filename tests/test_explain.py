import json
import shutil
from pathlib import Path

import pytest

from gokit.cli.main import main

TERM = "GO:0000001"


def _args(root, formats="tsv,jsonl", batch=False):
    return [
        "enrich",
        "--studies" if batch else "--study",
        str(root / ("studies.tsv" if batch else "study.txt")),
        "--population",
        str(root / "population.txt"),
        "--assoc",
        str(root / "assoc.txt"),
        "--obo",
        str(root / "go-basic.obo"),
        "--out",
        str(root / "run"),
        "--out-formats",
        formats,
        "--cache-dir",
        str(root / "cache"),
    ]


def _make(tmp_path, batch=False):
    data = Path("tests/golden") / ("batch" if batch else "single") / "input"
    root = tmp_path / "source"
    shutil.copytree(data, root)
    if batch:
        (root / "studies.tsv").write_text("a\tstudy_a.txt\nb\tstudy_b.txt\n")
    return root


@pytest.mark.parametrize("fmt", ["tsv", "jsonl", "parquet"])
def test_replay_inputs_after_move(tmp_path, capsys, fmt):
    if fmt == "parquet":
        pytest.importorskip("pyarrow")
    root = _make(tmp_path)
    obo = root / "go-basic.obo"
    obo.write_text(
        obo.read_text()
        .replace("id: GO:0000001", "id: GO:0000001\nname: parent process")
        .replace("is_a:", "relationship: part_of")
    )
    assert (
        main([*_args(root, fmt), "--relationships", "is_a,part_of", "--store-items", "always"]) == 0
    )
    root = root.rename(tmp_path / "moved")
    args = ["explain", "--run", str(root / "run"), "--go-id", TERM]
    capsys.readouterr()
    assert main([*args, "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["verification"] == "replayed"
    assert payload["contingency_table"] == [[2, 0], [0, 2]]
    assert payload["expected"] == 1 and payload["fold_enrichment"] == 2
    assert payload["p_uncorrected"] == payload["p_adjusted"] == 1 / 3
    assert payload["alternative"] == "two-sided"
    assert payload["method"] == "fdr_bh" and payload["family_size"] == 3
    assert payload["name"] == "parent process"
    assert payload["study_items"] == ["gene1", "gene2"]
    assert payload["gene_sources"]["gene1"] == ["GO:0000002"]
    assert payload["paths"]["GO:0000002"] == [["GO:0000002", "part_of", TERM]]
    assert main(args) == 0
    text = capsys.readouterr().out
    assert "gene1" in text and "part_of" in text and "parent process" in text


def test_batch_replay_and_changes(tmp_path, capsys):
    root = _make(tmp_path, batch=True)
    assert main(_args(root, batch=True)) == 0
    args = ["explain", "--run", str(root / "run.manifest.json"), "--go-id", "GO:0000002", "--json"]
    assert main(args) == 1
    assert "--study-id" in capsys.readouterr().err
    assert main([*args, "--study-id", "missing"]) == 1
    args += ["--study-id", "b"]
    assert main(args) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["study_id"] == "b"
    assert result["study_items"] == []
    assert result["direction"] == "under" and result["p_adjusted"] == 0.5
    (root / "study_b.txt").write_text("gene1\n")
    assert main(args) == 1
    assert "changed" in capsys.readouterr().err
    assert main([*args, "--no-replay"]) == 0
    assert json.loads(capsys.readouterr().out)["verification"] == "output-only"
    with (root / "run/all_studies.jsonl").open("a") as f:
        f.write("\n")
    assert main([*args, "--no-replay"]) == 1


def test_standalone_row_limits_and_legacy(tmp_path, capsys):
    root = _make(tmp_path)
    assert main([*_args(root, "tsv"), "--test-direction", "legacy"]) == 0
    assert main(["explain", "--run", str(root / "run.tsv"), "--go-id", TERM]) == 0
    assert "selected-tail" in capsys.readouterr().out
    path = Path("tests/golden/single/expected/goea.jsonl")
    args = ["explain", "--result-json", str(path), "--json"]
    assert main(args) == 1
    assert main([*args, "--go-id", TERM]) == 0
    p = json.loads(capsys.readouterr().out)
    assert p["verification"] == "row-only" and p["method"] is None and p["paths"] is None
    missing = tmp_path / "bad.json"
    for data in ["{}", '{"a":1}', "invalid", json.dumps({**p, "study_count": 100})]:
        missing.write_text(data)
        assert main(["explain", "--result-json", str(missing)]) == 1


def test_manifest_bound_report_and_corrections(tmp_path, capsys):
    import hashlib

    root = _make(tmp_path)
    assert main(_args(root)) == 0
    prefix = root / "run"
    assert main(["report", "--run", str(prefix)]) == 0
    report = (root / "run.report.md").read_text()
    assert "Study coverage" in report and "two-sided" in report and "fdr_bh" in report
    path = root / "run.jsonl"
    rows = path.read_text().splitlines()
    record = json.loads(rows[-1])
    record["p_adjusted"] = 0.42
    rows[-1] = json.dumps(record)
    path.write_text("\n".join(rows) + "\n")
    metadata = root / "run.manifest.json"
    data = json.loads(metadata.read_text())
    for output in data["outputs"]:
        if output["label"] == "results:jsonl":
            output["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    metadata.write_text(json.dumps(data))
    assert main(["explain", "--run", str(prefix), "--go-id", TERM]) == 1
    assert "p_adjusted" in capsys.readouterr().err


def test_direct_path_and_single_object(tmp_path, capsys):
    root = _make(tmp_path)
    assert main([*_args(root), "--no-propagate-counts"]) == 0
    capsys.readouterr()
    assert main(["explain", "--run", str(root / "run"), "--go-id", "GO:0000002", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["paths"] == {"GO:0000002": []}
    path = root / "standalone.json"
    path.write_text(json.dumps(data, indent=2))
    assert main(["explain", "--result-json", str(path)]) == 0
    assert "unavailable" in capsys.readouterr().out


def test_unavailable_source_or_missing_run(tmp_path, capsys):
    root = _make(tmp_path)
    args = ["explain", "--run", str(root / "run"), "--go-id", TERM]
    assert main(args) == 1
    assert main([*_args(root), "--dry-run"]) == 0
    assert main(args) == 1
    assert main(_args(root)) == 0
    (root / "assoc.txt").unlink()
    assert main(args) == 1
    assert "unavailable" in capsys.readouterr().err
    assert main([*args, "--no-replay"]) == 0


@pytest.mark.parametrize(
    "field,value",
    [("alternative", "under"), ("family", "study_hits"), ("id_mode", "int"), ("format", "gpad")],
)
def test_replay_rejects_inconsistent_settings(tmp_path, capsys, field, value):
    root = _make(tmp_path)
    assert main(_args(root)) == 0
    path = root / "run.manifest.json"
    data = json.loads(path.read_text())
    data["settings"][field] = value
    path.write_text(json.dumps(data))
    assert main(["explain", "--run", str(path), "--go-id", TERM]) == 1
    assert "inconsistent" in capsys.readouterr().err.lower()


@pytest.mark.parametrize("fmt", ["tsv", "jsonl", "parquet"])
def test_report_uses_verified_primary_and_protects_files(tmp_path, fmt):
    if fmt == "parquet":
        pytest.importorskip("pyarrow")
    root = _make(tmp_path, True)
    assert main(_args(root, fmt, True)) == 0
    path = root / "run" / f"all_studies.{fmt}"
    args = ["report", "--run", str(path)]
    assert main(args) == 0
    assert TERM in path.with_suffix(".report.md").read_text()
    for target in [path, root / "run.manifest.json", root / "study_a.txt"]:
        before = target.read_bytes()
        assert main([*args, "--out", str(target)]) == 1
        assert before == target.read_bytes()
    assert main([*args, "--top-n", "0"]) == 1
    assert main(["report", "--run", str(root / "run")]) == 0
