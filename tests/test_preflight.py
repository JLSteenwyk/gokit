import json
from importlib.metadata import version
from pathlib import Path

import pytest

from gokit import __version__
from gokit.cli.main import main


@pytest.fixture()
def inputs(tmp_path: Path):
    fixtures = {
        "pop": "A\nB\nC\nD\n",
        "one": "A\nA\nB\nZ\n",
        "two": "C\nD\n",
        "assoc": "A GO:0000009\nB GO:0000003\nC GO:0000004\nC GO:0099999\nD GO:0000002\nbad\n",
        "obo": (
            "format-version: 1.2\ndata-version: example\n\n"
            "[Term]\nid: GO:0000001\nname: parent\nnamespace: biological_process\n\n"
            "[Term]\nid: GO:0000002\nname: child\nnamespace: biological_process\n"
            "alt_id: GO:0000009\nrelationship: part_of GO:0000001\n\n"
            "[Term]\nid: GO:0000003\nnamespace: biological_process\nis_obsolete: true\n\n"
            "[Term]\nid: GO:0000004\nnamespace: molecular_function\n"
        ),
        "batch": "first\tone\nsecond\ttwo\n",
    }
    for name, content in fixtures.items():
        (tmp_path / name).write_text(content)
    return [
        "--population",
        str(tmp_path / "pop"),
        "--assoc",
        str(tmp_path / "assoc"),
        "--obo",
        str(tmp_path / "obo"),
        "--cache-dir",
        str(tmp_path / "cache"),
        "--relationships",
        "is_a,part_of",
    ]


def test_preflight_and_dry_run_use_same_counts(inputs, tmp_path, capsys):
    common = inputs + ["--studies", str(tmp_path / "batch")]
    assert main(["validate", *common, "--json"]) == 0
    info = json.loads(capsys.readouterr().out)
    assert info["population"]["annotated"] == 3
    assert info["association"]["aliases"] == 1
    assert info["association"]["unknown"] == 1
    assert info["association"]["obsolete"] == 1
    assert info["association"]["malformed"] == 1
    first = info["studies"]["first"]
    assert first["duplicates"] == first["outside_population"] == first["annotated"] == 1
    assert first["effective"] == 2
    assert main(["validate", *common, "--strict"]) == 1
    assert main(["enrich", *common, "--out", str(tmp_path / "dry"), "--dry-run"]) == 0
    assert not (tmp_path / "dry").exists()
    dry = json.loads((tmp_path / "dry.manifest.json").read_text())
    assert dry["diagnostics"] == info
    assert dry["dry_run"] and dry["outputs"] == []
    assert len(dry["inputs"]) == 6


def test_manifest_binds_members_settings_and_primary_outputs(inputs, tmp_path):
    args = [
        "enrich",
        *inputs,
        "--studies",
        str(tmp_path / "batch"),
        "--out",
        str(tmp_path / "result"),
    ]

    def run():
        assert main(args) == 0
        return json.loads((tmp_path / "result.manifest.json").read_text())

    first = run()
    assert first["gokit_version"] == version("gokit") == __version__
    assert first["schema_version"] == "2"
    assert first["family_sizes"] == {"first": 3, "second": 3}
    assert first["settings"]["alternative"] == "two-sided"
    assert first["ontology"]["data_version"] == "example"
    assert first["relationships"] == ["is_a", "part_of"]
    assert first["dependencies"]["matplotlib"] == version("matplotlib")
    assert first["argv"][0] == "enrich"
    assert any(r["path"].endswith("all_studies.jsonl") for r in first["outputs"])
    (tmp_path / "one").write_text("A\nD\n")
    second = run()

    def hashes(m):
        return {r["label"]: r["sha256"] for r in m["inputs"]}

    assert [k for k, v in hashes(first).items() if hashes(second)[k] != v] == ["study:first"]
    assert len(hashes(first)) == 6


@pytest.mark.parametrize("kind", ["validate", "dry", "enrich"])
@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("one", "X\n"),
        ("one", "# none\n"),
        ("two", ""),
        ("batch", "same\tone\nsame\ttwo\n"),
        ("batch", "a\tmissing\n"),
        ("batch", "b\tone\textra\n"),
        ("batch", "# all\n"),
        ("pop", "X\n"),
        ("assoc", "A GO:0000003\n"),
        ("obo", "format-version: 1.2\n"),
    ],
)
def test_unusable_input_fails_before_output(inputs, tmp_path, key, value, kind):
    (tmp_path / key).write_text(value)
    args = [
        "validate" if kind == "validate" else "enrich",
        *inputs,
        "--studies",
        str(tmp_path / "batch"),
    ]
    if kind != "validate":
        args += ["--out", str(tmp_path / "bad")]
    if kind == "dry":
        args.append("--dry-run")
    assert main(args) == 1
    assert not (tmp_path / "bad").exists()
    assert not (tmp_path / "bad.manifest.json").exists()


@pytest.mark.parametrize(
    "opt",
    [
        ["--fdr-resamples", "30"],
        ["--alpha", "nan"],
        ["--alpha", "1.1"],
        ["--out-formats", "csv"],
        ["--relationships", "regulates"],
        ["--include-evidence", "IDB"],
        ["--compare-semantic"],
        ["--semantic-top-k", "-1"],
    ],
)
def test_no_silent_unsupported_settings(tmp_path, inputs, opt):
    assert (
        main(
            [
                "enrich",
                *inputs,
                "--study",
                str(tmp_path / "one"),
                "--out",
                str(tmp_path / "bad"),
                *opt,
            ]
        )
        == 1
    )


def test_batch_member_names_are_unique_local_files(tmp_path, inputs):
    (tmp_path / "batch").write_text("../test\tone\n")
    assert main(["validate", *inputs, "--studies", str(tmp_path / "batch")]) == 1


def test_honest_ids_and_coverage(tmp_path, inputs, capsys):
    (tmp_path / "assoc").write_text("101 GO:0000002\nplain GO:0000002\n")
    (tmp_path / "pop").write_text("00101\nplain\n")
    (tmp_path / "one").write_text("00101\n")
    args = ["validate", *inputs, "--study", str(tmp_path / "one")]
    assert main([*args, "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["id_mode"] == "str" and data["population"]["effective"] == 2
    assert data["studies"]["study"]["annotated"] == 0
    assert main([*args, "--id-type", "int"]) == 0
    result = capsys.readouterr()
    assert "Eligible GO terms: 2" in result.out
    assert "normalization loss" in result.err


def test_preserve_prior_results_on_late_failure(tmp_path, inputs, monkeypatch):
    from gokit.cli import enrich

    args = ["enrich", *inputs, "--study", str(tmp_path / "one"), "--out", str(tmp_path / "old")]
    prior = tmp_path / "old.tsv"
    prior.write_text("earlier\n")

    def failed(*args, **kwargs):
        raise OSError("failed during writing")

    monkeypatch.setattr(enrich, "write_jsonl", failed)
    assert main(args) == 1
    assert prior.read_text() == "earlier\n"
    assert not (tmp_path / "old.manifest.json").exists()


def test_collision_cannot_clobber_inputs(tmp_path, inputs):
    original = (tmp_path / "one").read_text()
    args = [
        "enrich",
        *inputs,
        "--study",
        str(tmp_path / "one"),
        "--out",
        str(tmp_path / "x"),
        "--manifest",
        str(tmp_path / "one"),
    ]
    assert main(args) == 1
    assert (tmp_path / "one").read_text() == original


def test_reject_ambiguous_relative_paths(tmp_path, inputs, monkeypatch):
    nested = tmp_path / "nested"
    nested.mkdir()
    (nested / "one").write_text("C\n")
    monkeypatch.chdir(nested)
    assert main(["validate", *inputs, "--studies", str(tmp_path / "batch")]) == 1


def test_bad_gene_list_and_unknown_namespace(tmp_path, inputs):
    args = ["validate", *inputs, "--study", str(tmp_path / "one")]
    assert main([*args, "--namespace", "CC"]) == 1
    (tmp_path / "one").write_text("A B\n")
    assert main(args) == 1


def test_console_script_argument_forwarding(tmp_path, inputs, monkeypatch):
    from gokit.cli import aliases

    args = [*inputs, "--study", str(tmp_path / "one")]
    monkeypatch.setattr("sys.argv", ["gk_validate", *args])
    assert aliases.validate_main() == aliases.validate_main(args) == 0


def test_ambiguous_local_names_are_scoped_to_the_population(inputs, tmp_path, capsys):
    pair = "DB1\tA\tx\tinvolved_in\tGO:0000001\tPMID:1\tIDA\n"
    source = tmp_path / "assoc"
    source.write_text(
        "!gaf-version: 2.2\n"
        + pair
        + pair.replace("DB1", "DB2")
        + pair.replace("\tA\t", "\tZ\t")
        + pair.replace("\tA\t", "\tZ\t").replace("DB1", "DB2")
    )
    (tmp_path / "one").write_text("A\n")
    args = [*inputs, "--study", str(tmp_path / "one")]
    assert main(["validate", *args, "--json"]) == 0
    info = json.loads(capsys.readouterr().out)
    assert info["association"]["ambiguous_local_ids"] == 1
    assert info["association"]["ambiguous_examples"] == ["A"]
    assert any("--assoc-id qualified" in warning for warning in info["warnings"])
    assert main(["validate", *args, "--strict"]) == 1
    assert "--assoc-id qualified" in capsys.readouterr().err
    (tmp_path / "one").write_text("DB1:A\n")
    (tmp_path / "pop").write_text("DB1:A\nDB2:A\n")
    assert main(["validate", *args, "--assoc-id", "qualified", "--strict", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["population"]["annotated"] == 2
