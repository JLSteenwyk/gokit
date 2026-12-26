"""Offline characterization of JLSteenwyk/gokit. Run after installing gokit and SciPy."""

from __future__ import annotations

import io
import json
import platform
from contextlib import redirect_stdout
from importlib.metadata import version
from math import comb, isclose
from pathlib import Path
from tempfile import TemporaryDirectory

import gokit
from gokit.cli.main import main
from gokit.core.enrichment import run_ora
from gokit.io.assoc import read_associations
from scipy.stats import fisher_exact


def tail_check() -> dict:
    # Every size-four study drawn from 12 genes belongs to one of five tables.
    genes = "abcdefghijkl"
    term = "GO:0000001"
    weights = [comb(6, k) * comb(6, 4 - k) for k in range(5)]
    total = comb(12, 4)
    assert sum(weights) == total
    cases = []
    for k, weight in enumerate(weights):
        table = [[k, 4 - k], [6 - k, 2 + k]]
        study = set(genes[:k] + genes[6 : 10 - k])
        (row,) = run_ora(
            study_genes=study,
            population_genes=set(genes),
            gene_to_go={g: {term} for g in genes[:6]},
            go_to_namespace={term: "biological_process"},
            namespace_filter="all",
        )
        assert (row.pop_n, row.pop_count, row.study_n, row.study_count) == (12, 6, 4, k)
        reference = float(fisher_exact(table, alternative="two-sided").pvalue)
        exact = sum(w for w in weights if w <= weight) / total
        assert isclose(reference, exact, rel_tol=1e-12)
        cases.append(
            {
                "table": table,
                "study_subsets": weight,
                "gokit_default_raw_p": row.p_uncorrected,
                "scipy_two_sided_raw_p": reference,
            }
        )
    return {
        "population": 12,
        "annotated": 6,
        "study_size": 4,
        "all_possible_studies": total,
        "cases": cases,
        "subsets_with_raw_p_at_most_0.05": {
            key: sum(c["study_subsets"] for c in cases if c[key] <= 0.05)
            for key in ("gokit_default_raw_p", "scipy_two_sided_raw_p")
        },
    }


def read_fixture(path: Path, text: str) -> dict:
    path.write_text(text, encoding="utf-8")
    return {k: sorted(v) for k, v in read_associations(path, "auto").items()}


def annotation_check(root: Path) -> dict:
    # Synthetic identifiers and terms, with field positions from the GO specifications.
    header = "!generated-by: TEST\n!date-generated: 2025-01-01T00:00\n"
    gaf = "!gaf-version: 2.2\n" + header
    gpad = "!gpad-version: 2.0\n" + header
    for gene, negation in (("A", ""), ("B", "NOT")):
        relation = "NOT|involved_in" if negation else "involved_in"
        gaf += (
            f"TEST\t{gene}\t{gene}\t{relation}\tGO:0000001\tPMID:1\tIDA\t\tP\t\t\t"
            "protein\ttaxon:559292\t20250101\tTEST\t\t\n"
        )
        gpad += (
            f"TEST:{gene}\t{negation}\tRO:0002331\tGO:0000001\tPMID:1\tECO:0000314"
            "\t\t\t2025-01-01\tTEST\t\t\n"
        )
    return {
        "positive_object": "A",
        "negated_object": "B",
        "gaf_2.2_observed": read_fixture(root / "test.gaf", gaf),
        "gpad_2.0_observed": read_fixture(root / "test.gpad", gpad),
    }


def manifest_check(root: Path) -> dict:
    files = {
        "population": "A\nB\nC\nD\n",
        "assoc": "A GO:0000001\nB GO:0000001\n",
        "obo": "format-version: 1.2\n\n[Term]\nid: GO:0000001\nnamespace: biological_process\n",
        "first": "A\nB\n",
        "second": "B\nC\n",
        "studies": f"one\t{root / 'first'}\ntwo\t{root / 'second'}\n",
    }
    for name, data in files.items():
        (root / name).write_text(data, encoding="utf-8")
    args = ["enrich", "--out", str(root / "results"), "--cache-dir", str(root / "cache")]
    for name in ("population", "assoc", "obo", "studies"):
        args += [f"--{name}", str(root / name)]
    with redirect_stdout(io.StringIO()):
        rc = main(args)
    assert rc == 0
    manifest = json.loads((root / "results.manifest.json").read_text(encoding="utf-8"))
    return {
        "gokit_version": manifest["gokit_version"],
        "files_supplied_including_studies": sorted(files),
        "files_hashed_in_inputs": sorted(
            Path(item["path"]).name for item in manifest["inputs"] if item.get("sha256")
        ),
    }


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        result = {
            "python": platform.python_version(),
            "gokit_distribution": version("gokit"),
            "gokit_module": gokit.__version__,
            "scipy": version("scipy"),
            "single_term": tail_check(),
            "annotations": annotation_check(Path(tmp)),
            "batch_manifest": manifest_check(Path(tmp)),
        }
    print(json.dumps(result, indent=2, sort_keys=True))
