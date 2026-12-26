"""Inspect GOATOOLS Wang sums under repeated construction with one fixed hash seed."""

from __future__ import annotations

import argparse
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from benchlib import WORK, table
from goatools.obo_parser import GODag
from goatools.semsim.termwise.wang import SsWang
from validate_semantic import fixture


def check(path: Path):
    if os.environ.get("PYTHONHASHSEED") != "0":
        raise ValueError("Launch this diagnostic with PYTHONHASHSEED=0")
    fields = ["build", "term", "contributions", "shared_order", "reference_score", "fsum_score"]
    with TemporaryDirectory() as tmp, table(path, fields) as out:
        source = Path(tmp) / "graph.obo"
        ids, _ = fixture(source)
        term = ids[4]
        graphs = []
        profiles = set()
        seen = set()
        for n in range(100):
            dag = GODag(str(source), optional_attrs={"relationship"}, prt=None)
            # Keep previous allocations alive when evaluating object iteration order.
            graphs.append(dag)
            reference = SsWang(ids, dag, relationships={"part_of"})
            subgraph = reference.go2dag[term]
            sv = subgraph.go2svalue
            profiles.add(tuple(sorted(sv.items())))
            shared = set(subgraph.goids).intersection(subgraph.goids)
            values = subgraph.get_svalues(shared)
            observed = reference.get_sim(term, term)
            direct = sum(values * 2) / (2 * sum(sv.values()))
            stable = math.fsum(values * 2) / (2 * math.fsum(sv.values()))
            if direct != observed or stable != 1.0:
                raise ValueError("Check the reference calculation and order")
            seen.add(observed)
            out.writerow(
                [
                    n,
                    term,
                    ",".join(f"{t}={v}" for t, v in sv.items()),
                    ",".join(shared),
                    observed,
                    stable,
                ]
            )
    if len(profiles) != 1:
        raise ValueError("Different underlying ancestor contributions")
    print("Distinct reference self-scores in 100 builds", sorted(seen))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=WORK / "wang_order.tsv")
    check(parser.parse_args().out)
