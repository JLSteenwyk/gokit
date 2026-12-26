"""The assigned object is distinct from negation and the relation."""

import gzip
import json
from pathlib import Path

import pytest

from gokit.cli.main import main
from gokit.io.assoc import read_associations

TERM = "GO:0000002"
PARENT = "GO:0000001"


def gaf(gene, negative=False):
    rel = "NOT|involved_in" if negative else "involved_in"
    return (
        f"TEST\t{gene}\t{gene}\t{rel}\t{TERM}\tPMID:1\tIDA\t\tP\t\t\tprotein\t"
        "taxon:559292\t20250101\tTEST\t\t\n"
    )


def gpad(gene, negative=False):
    neg = "NOT" if negative else ""
    return (
        f"TEST:{gene}\t{neg}\tRO:0002331\t{TERM}\tPMID:1\tECO:0000314\t\t\t2025-01-01\tTEST\t\t\n"
    )


def gpa(gene, negative=False):
    rel = "NOT|involved_in" if negative else "involved_in"
    return f"TEST\t{gene}\t{rel}\t{TERM}\tPMID:1\tECO:0000314\t\t\t20250101\tTEST\t\t\n"


def gene2go(gene, negative=False):
    rel = "NOT" if negative else "-"
    return f"559292\t{gene}\t{TERM}\tIDA\t{rel}\tterm\t1\tProcess\n"


@pytest.mark.parametrize(
    ("fmt", "header", "row", "expected"),
    [
        ("gaf", "!gaf-version: 2.2\n", gaf, "101"),
        ("gaf", "!gaf-version: 2.1\n", gaf, "101"),
        ("gpad", "!gpad-version: 2.0\n", gpad, "TEST:101"),
        ("gpad", "!gpa-version: 1.2\n", gpa, "101"),
        (
            "gene2go",
            "#tax_id\tGeneID\tGO_ID\tEvidence\tQualifier\tGO_term\tPubMed\tCategory\n",
            gene2go,
            "101",
        ),
    ],
)
def test_positive_only(tmp_path, fmt, header, row, expected):
    data = tmp_path / "data.tsv"
    data.write_text(header + row("101") * 2 + row("102", True) + row("101", True))
    for mode in [fmt, "auto"]:
        assert read_associations(data, mode) == {expected: {TERM}}


@pytest.mark.parametrize("propagate", [True, False])
def test_gpad_evidence_through_cli(tmp_path: Path, propagate: bool):
    for name, text in {
        "study": "TEST:A\nTEST:B\n",
        "population": "TEST:A\nTEST:B\nTEST:C\n",
        "assoc": "!gpad-version: 2.0\n" + gpad("A") + gpad("B", True) + gpad("A"),
        "obo": f"[Term]\nid: {PARENT}\nnamespace: biological_process\n\n"
        f"[Term]\nid: {TERM}\nnamespace: biological_process\nis_a: {PARENT}\n",
    }.items():
        (tmp_path / name).write_text(text)
    args = ["enrich", "--out", str(tmp_path / "test"), "--store-items", "always"]
    for key in ["study", "population", "assoc", "obo"]:
        args += ["--" + key, str(tmp_path / key)]
    if not propagate:
        args += ["--no-propagate-counts"]
    assert main(args) == 0
    rows = [json.loads(x) for x in (tmp_path / "test.jsonl").read_text().splitlines()]
    assert {r["go_id"] for r in rows} == ({PARENT, TERM} if propagate else {TERM})
    for row in rows:
        assert (row["study_count"], row["pop_count"]) == (1, 1)
        assert row["study_items"] == row["pop_items"] == ["TEST:A"]


def test_compressed_and_filtering(tmp_path):
    from gokit.io.assoc import load_associations

    f = tmp_path / "tmp.gaf.gz"
    with gzip.open(f, "wt") as out:
        out.write(
            "!gaf-version: 2.2\n"
            + gaf("A") * 2
            + gaf("B", True)
            + gaf("C").replace("IDA", "IEA")
            + "bad\n"
        )
    result = load_associations(f, "auto", exclude_evidence={"IEA"}, id_style="qualified")
    assert result.mapping == {"TEST:A": {TERM}}
    assert result.version == "2.2"
    assert result.counts == dict(rows=5, duplicates=1, negated=1, filtered=1, malformed=1)
    assert result.invalid_lines == [6]


def test_bad_versions_and_filters(tmp_path):
    from gokit.io.assoc import load_associations

    path = tmp_path / "data"
    path.write_text("!gpad-version: 3.1\n" + gpad("A"))
    with pytest.raises(ValueError, match="version"):
        load_associations(path, "auto")
    path.write_text("A GO:000000123\nB notGO:0000001\nC GO:0000001;GO:0000002\n")
    assert read_associations(path, "auto") == {"C": {PARENT, TERM}}
    with pytest.raises(ValueError, match="evidence"):
        load_associations(path, "id2gos", include_evidence={"IDA"})


def test_detect_layout_and_preserve_namespace(tmp_path):
    from gokit.io.assoc import load_associations

    path = tmp_path / "data.tsv"
    for data in [gpad("A"), gpa("A"), gaf("A")]:
        path.write_text(data)
        assert load_associations(path, id_style="local").mapping == {"A": {TERM}}
        assert load_associations(path, id_style="qualified").mapping == {"TEST:A": {TERM}}
    path.write_text(gene2go("101"))
    assert load_associations(path, include_evidence={"IDA"}).mapping == {"101": {TERM}}
    path.write_text("!gpad-version: 2.0\n" + gpa("A") + gpad("B"))
    result = load_associations(path)
    assert result.mapping == {"TEST:B": {TERM}}
    assert result.invalid_lines == [2]
    with pytest.raises(ValueError, match="Unexpected"):
        load_associations(path, "gaf")
    with pytest.raises(ValueError, match="include and exclude"):
        load_associations(path, include_evidence={"X"}, exclude_evidence={"X"})


def test_reject_invalid_input_settings(tmp_path):
    from gokit.io.assoc import load_associations

    path = tmp_path / "data.tsv"
    path.write_text("A GO:0000001\n")
    for options in [{"id_style": "bad"}, {"id_style": "local"}, {"assoc_format": "unsupported"}]:
        with pytest.raises(ValueError):
            load_associations(path, **options)
    path.write_text("!gaf-version: 2.2\n" + gaf("A") + "!gaf-version: 2.1\n")
    with pytest.raises(ValueError, match="late"):
        load_associations(path)


@pytest.mark.parametrize(
    ("header", "row"),
    [("!gaf-version: 2.2", gaf), ("!gpad-version: 2.0", gpad), ("!gpa-version: 1.2", gpa)],
)
def test_local_ids_do_not_hide_database_collisions(tmp_path, header, row):
    from gokit.io.assoc import load_associations

    source = tmp_path / "positive"
    source.write_text(
        header
        + "\n"
        + row("A")
        + row("A").replace("TEST", "OTHER")
        + row("B")
        + row("B", True).replace("TEST", "OTHER")
    )
    local = load_associations(source, id_style="local")
    assert local.ambiguous_local_ids == {"A"}
    if header.startswith("!gaf"):
        with pytest.warns(UserWarning, match="multiple databases"):
            read_associations(source, "gaf")
    assert local.mapping == {"A": {TERM}, "B": {TERM}}
    qualified = load_associations(source, id_style="qualified")
    assert not qualified.ambiguous_local_ids
    assert set(qualified.mapping) == {"TEST:A", "OTHER:A", "TEST:B"}
    source.write_text(
        header
        + "\n"
        + row("A")
        + row("A")
        .replace("TEST", "OTHER")
        .replace("IDA", "IEA")
        .replace("ECO:0000314", "ECO:0000501")
    )
    filtered = load_associations(source, id_style="local", exclude_evidence={"IEA", "ECO:0000501"})
    assert not filtered.ambiguous_local_ids
