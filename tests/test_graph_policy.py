import pytest

from gokit.cache.obo_cache import load_or_build_obo_cache
from gokit.io.obo import read_obo_graph


def node(index, *parents, extra="", ns="biological_process"):
    lines = ["[Term]", f"id: GO:{index:07d}", f"name: node {index}", f"namespace: {ns}"]
    for parent in parents:
        tag = "is_a:" if parent >= 0 else "relationship: part_of"
        lines.append(f"{tag} GO:{abs(parent):07d} ! parent")
    return "\n".join(lines) + "\n" + extra + "\n"


def test_diamond_aliases_obsolete_and_cache(tmp_path):
    path = tmp_path / "go.obo"
    path.write_text(
        "data-version: releases/example\n\n"
        + node(1)
        + node(2, 1)
        + node(3, 1)
        + node(4, 2, -3, extra="alt_id: GO:0000040\nrelationship: regulates GO:0000005\n")
        + node(5, extra="is_obsolete: true\nreplaced_by: GO:0000004\n")
    )
    default = load_or_build_obo_cache(path, tmp_path)
    child = "GO:0000004"
    assert default.go_to_ancestors[child] == {"GO:0000002", "GO:0000001"}
    policy = ("is_a", "part_of")
    graph = load_or_build_obo_cache(path, tmp_path, relationships=policy)
    assert default.cache_path != graph.cache_path
    assert graph.go_to_ancestors[child] == {"GO:0000002", "GO:0000003", "GO:0000001"}
    assert graph.part_of[child] == {"GO:0000003"}
    assert graph.alt_ids == {"GO:0000040": child}
    assert "GO:0000005" not in graph.go_to_namespace
    assert graph.obsolete == {"GO:0000005"}
    assert graph.names[child] == "node 4"
    warm = load_or_build_obo_cache(path, tmp_path, relationships=policy[::-1])
    assert warm.cache_hit and graph.names == warm.names and graph.part_of == warm.part_of
    graph.cache_path.write_text("{")
    assert not load_or_build_obo_cache(path, tmp_path, relationships=policy).cache_hit
    assert read_obo_graph(path)[2].data_version == "releases/example"
    with pytest.raises(ValueError, match="regulates"):
        load_or_build_obo_cache(path, tmp_path, relationships=["regulates"])


@pytest.mark.parametrize(
    ("data", "match"),
    [
        (node(1, 2) + node(2, 1), "[Cc]ycle"),
        (node(1, 2), "parent"),
        (node(1) + node(1), "Duplicate"),
        (node(1) + node(2, extra="alt_id: GO:0000001\n"), "alias"),
        (node(1) + node(2, extra="is_obsolete: true\nalt_id: GO:0000001\n"), "alias"),
        (node(2, extra="is_obsolete: true\nalt_id: GO:0000001\n") + node(1), "Duplicate"),
        ("[Term]\nid: GO:12\n", "identifier"),
        ("[Term]\nid: GO:0000001\n", "namespace"),
    ],
)
def test_malformed_graph(tmp_path, data, match):
    path = tmp_path / "go.obo"
    path.write_text(data)
    with pytest.raises(ValueError, match=match):
        load_or_build_obo_cache(path, tmp_path)


def test_cross_aspect_and_typedef(tmp_path):
    path = tmp_path / "go.obo"
    path.write_text(node(1) + node(2, 1, ns="molecular_function") + "[Typedef]\nid: part_of\n")
    graph = load_or_build_obo_cache(path, tmp_path)
    assert graph.cross_namespace_edges == 1
    assert len(graph.go_to_namespace) == 2
