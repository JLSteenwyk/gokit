"""One isolated measurement for run_performance.py. Imports inside timing boundaries matter."""

from __future__ import annotations

import contextlib
import io
import json
import resource
import sys
from pathlib import Path
from time import perf_counter, process_time

from benchlib import save_json, table


def peak_mib():
    # VmHWM belongs to the exec'd process. ru_maxrss may include a larger parent before exec.
    if sys.platform.startswith("linux"):
        for line in Path("/proc/self/status").read_text().splitlines():
            if line.startswith("VmHWM:"):
                return int(line.split()[1]) / 1024
    scale = 2**20 if sys.platform == "darwin" else 1024
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / scale


def cli(spec, root, cache):
    capture = io.StringIO()
    args = [
        "enrich",
        "--studies",
        str(root / "studies.tsv"),
        "--population",
        str(root / "population.txt"),
        "--obo",
        spec["obo"],
        "--assoc",
        str(root / "direct.tsv"),
        "--assoc-format",
        "id2gos",
        "--id-type",
        "str",
        "--out",
        str(root / "output"),
        "--cache-dir",
        cache,
        "--out-formats",
        "tsv",
        "--store-items",
        "never",
    ]
    with contextlib.redirect_stdout(capture):
        start = perf_counter()
        t = process_time()
        from gokit.cli.main import main

        code = main(args)
        elapsed, cpu, peak = perf_counter() - start, process_time() - t, peak_mib()
    if code != 0:
        raise RuntimeError(capture.getvalue())
    return {"elapsed_s": elapsed, "cpu_s": cpu, "peak_mib": peak}


def api(spec, root, mode):
    genes = set((root / "population.txt").read_text().splitlines())
    studies = {}
    for line in (root / "studies.tsv").read_text().splitlines():
        name, path = line.split("\t")
        studies[name] = set((root / path).read_text().splitlines())
    mapping = {}
    for line in (root / "expanded.tsv").read_text().splitlines():
        g, terms = line.split("\t")
        mapping[g] = set(terms.split(";"))
    with_items = mode == "items"
    if mode == "goatools":
        from goatools.go_enrichment import GOEnrichmentStudy
        from goatools.obo_parser import GODag
        from scipy.stats import fisher_exact  # noqa: F401
        from statsmodels.stats.multitest import multipletests  # noqa: F401

        dag = GODag(spec["obo"], prt=None)

        def setup():
            return GOEnrichmentStudy(
                genes,
                mapping,
                dag,
                methods=["fdr_bh"],
                propagate_counts=False,
                alternative="two-sided",
                log=None,
            )

        def analyze(engine, s):
            return engine.run_study(s, log=None)
    else:
        if mode == "upstream":
            sys.path.insert(0, str(root / "upstream"))
        from gokit.core import enrichment

        if mode == "upstream" and not Path(enrichment.__file__).is_relative_to(root / "upstream"):
            raise ValueError("Baseline import did not use the pinned upstream tree")
        if spec["obo"]:
            from gokit.io.obo import read_ontology

            namespaces = read_ontology(Path(spec["obo"])).go_to_namespace
        else:
            namespaces = dict.fromkeys(set.union(*mapping.values()), "biological_process")
        alternative = "legacy" if mode == "legacy" else "both"

        def setup():
            return enrichment.OraRunner(
                population_genes=genes, gene_to_go=mapping, go_to_namespace=namespaces
            )

        def analyze(engine, s):
            return engine.run_study(
                study_genes=s,
                namespace_filter="all",
                store_items=with_items,
                test_direction=alternative,
            )

    start = perf_counter()
    t = process_time()
    engine = setup()
    ready = perf_counter()
    results = {}
    times = []
    for name, study in studies.items():
        stamp = perf_counter()
        results[name] = analyze(engine, study)
        times.append(perf_counter() - stamp)
    elapsed, cpu, peak = perf_counter() - start, process_time() - t, peak_mib()
    # Verification and export are deliberately outside the API clock.
    with table(
        root / "verification.tsv",
        [
            "study_id",
            "GO",
            "study_count",
            "study_n",
            "pop_count",
            "pop_n",
            "p_uncorrected",
            "p_adjusted",
        ],
    ) as writer:
        for sid, rows in results.items():
            for r in sorted(rows, key=lambda x: x.GO if mode == "goatools" else x.go_id):
                if mode == "goatools":
                    goid, adj = r.GO, r.p_fdr_bh
                else:
                    goid, adj = r.go_id, r.p_adjusted
                if with_items or mode == "goatools":
                    if (
                        len(r.study_items) != r.study_count
                        or len(r.pop_items) != r.pop_count
                        or r.study_items != r.pop_items.intersection(studies[sid])
                    ):
                        raise ValueError("Result member mismatch")
                writer.writerow(
                    [
                        sid,
                        goid,
                        r.study_count,
                        r.study_n,
                        r.pop_count,
                        r.pop_n,
                        float(r.p_uncorrected),
                        float(adj),
                    ]
                )
    return {
        "elapsed_s": elapsed,
        "cpu_s": cpu,
        "peak_mib": peak,
        "setup_s": ready - start,
        "inference_s": sum(times),
        "first_s": times[0],
        "subsequent_s": sum(times[1:]) / (len(times) - 1) if len(times) > 1 else "",
    }


if __name__ == "__main__":
    root, mode, cache = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    spec = json.loads((root / "case.json").read_text())
    result = cli(spec, root, cache) if mode in {"cold", "warm"} else api(spec, root, mode)
    save_json(root / "time.json", result)
