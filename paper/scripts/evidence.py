"""Derive manuscript values and tables from saved, per-observation records."""

from __future__ import annotations

import json
from math import comb, isclose
from pathlib import Path

import numpy as np
import pandas as pd
from release import PIN, VERSION
from statsmodels.stats.proportion import proportion_confint

PAPER = Path(__file__).resolve().parents[1]
INPUT = PAPER.parent / "benchmarks/results"
TABLES = PAPER / "tables"
OUTPUT = PAPER / "results"
CASES = {
    "fly_higher": "Fly, higher",
    "fly_lower": "Fly, lower",
    "plant_chloroplast": "Plant, chloroplast",
    "plant_mitochondrial": "Plant, mitochondria",
    "yeast_mitochondrial": "Yeast, mitochondria",
}
TERMS = ["GO:0032991", "GO:0005615", "GO:0071840"]


def read(name):
    return pd.read_csv(INPUT / name, sep="\t", float_precision="round_trip", keep_default_na=False)


def load(name):
    return json.loads((INPUT / (name + ".json")).read_text())


def require(test, description):
    if not test:
        raise ValueError(description)


def same(value, original, key):
    require(isclose(value, original, rel_tol=1e-12, abs_tol=1e-16), f"Mismatch in {key}")


def write(frame, name):
    TABLES.mkdir(parents=True, exist_ok=True)
    frame.to_csv(TABLES / (name + ".tsv"), na_rep="NA", index=False, sep="\t", lineterminator="\n")


def signed(frame):
    return set(zip(frame.GO, frame.direction, strict=True))


class Evidence:
    def __init__(self):
        self.values = {}
        self.claims = []

    def save(self, key, val, source, method):
        require(key not in self.values, f"Duplicate key {key}")
        if isinstance(val, np.generic):
            val = val.item()
        self.values[key] = val
        self.claims.append({"key": key, "value": val, "source": source, "derivation": method})

    def numeric(self):
        numeric = load("numeric")
        for name, other, tag in (
            ("fisher", "scipy", "fisher"),
            ("corrections", "statsmodels", "adjustment"),
        ):
            filename = name + ".tsv"
            frame = read(filename)
            self.save(name, len(frame), filename, "Number of results per reference")
            require(len(frame) == numeric[tag]["n"], name)
            all_errors = []
            for column, source in ((other, "python_reference"), ("R", "R")):
                x, y = frame.gokit, frame[column]
                diff = (x - y).abs()
                require(np.isfinite(diff).all() and x.between(0, 1).all(), name)
                if column == "R" and name == "fisher":
                    # Preserve R's one-ULP overshoot on modal tables as measured.
                    high = frame[y > 1]
                    require(
                        (high.gokit == 1).all() and (high.alternative == "both").all(),
                        "Unexpected overshoot",
                    )
                    require(y.between(0, np.nextafter(1.0, 2.0)).all(), name)
                    self.save("r_high", len(high), filename, "R sum one ULP above 1")
                else:
                    require(y.between(0, 1).all(), name)
                require((diff <= np.where(y >= 1e-4, 2e-12, 1e-8 * y)).all(), name)
                same(diff.max(), numeric[tag][source]["max_abs_error"], "Reference errors")
                flags = frame[(x <= 0.05) != (y <= 0.05)]
                require(len(flags) == numeric[tag][source]["threshold_disagreements"], name)
                if name == "fisher":
                    require(
                        set(zip(flags.a, flags.b, flags.c, flags.d, flags.alternative, strict=True))
                        == {(3, 0, 0, 3, "over"), (0, 3, 3, 0, "under")},
                        "Unexpected boundary",
                    )
                    require((flags.gokit == 1 / comb(6, 3)).all(), "Not the exact boundary")
                else:
                    require(flags.empty, "Unexpected adjusted mismatch")
                all_errors.append(diff.max())
            self.save(name + "_error", max(all_errors), filename, "Maximum absolute discrepancy")
            if name == "fisher":
                self.save("boundary", len(flags), filename, "Raw cutoff mismatches per reference")
                tables = frame.groupby(["a", "b", "c", "d"]).alternative.nunique()
                freq = (
                    frame.groupby(["a", "b", "c", "d", "alternative"]).size().unstack(fill_value=0)
                )
                require((tables == 3).all() and (freq.nunique(axis=1) == 1).all(), "Alternatives")
                self.save("tables", len(tables), filename, "Distinct contingency tables")
                self.save(
                    "table_inputs", len(frame) // 3, filename, "Table instances including repeats"
                )
        semantic = read("semantic.tsv")
        diff = (semantic.gokit - semantic.reference).abs()
        same(diff.max(), load("semantic")["maximum_absolute_error"], "Semantic results")
        self.save("semantic", len(diff), "semantic.tsv", "All metric and term-set pairs")
        self.save("semantic_error", diff.max(), "semantic.tsv", "Maximum absolute discrepancy")
        seed_data = read("semantic_seeds.tsv")
        checks = seed_data.groupby(["method", "study_a", "study_b"])
        require(
            len(checks) == len(semantic)
            and (checks.gokit.nunique() == 1).all()
            and (checks.seed.nunique() == 3).all(),
            "Unstable semantic scores",
        )
        self.save(
            "semantic_seeds",
            seed_data.seed.nunique(),
            "semantic_seeds.tsv",
            "Distinct interpreter hash seeds",
        )
        linkage = read("linkage.tsv")
        trees = linkage.groupby(["studies", "replicate"])
        require(
            all(len(x) == n - 1 and x["size"].iloc[-1] == n for (n, _), x in trees), "Cluster size"
        )
        delta = (linkage.distance - linkage.scipy_distance).abs().max()
        require(delta <= 1e-14, "Linkage height")
        self.save("merges", len(linkage), "linkage.tsv", "Average-linkage merges")
        self.save("trees", len(trees), "linkage.tsv", "Distinct validation matrices")
        self.save("linkage_error", delta, "linkage.tsv", "Maximum absolute height discrepancy")
        tests = read("tests.tsv")
        require(tests.passed.nunique() == 1 and (tests.skipped == 0).all(), "Test matrix")
        self.save("tests", tests.passed.min(), "tests.tsv", "Passing tests per interpreter")
        self.save("test_versions", len(tests), "tests.tsv", "Distinct interpreter runs")
        self.save("coverage", tests.total_pct.min(), "tests.tsv", "Minimum overall line coverage")
        self.save("critical", tests.iloc[:, 6:].min().min(), "tests.tsv", "Minimum module coverage")

    def readers(self):
        report = load("readers")
        summaries = list(report["excerpts"].values())
        controls = list(report["negation"].values())
        require(len(summaries) == len(controls) == 2, "Missing reader control")
        source = "readers.json"
        total = sum(r["rows"] for r in summaries)
        distinct = sum(r["policies"]["all"]["pairs"] for r in summaries)
        require(total == distinct + sum(r["duplicate_pairs"] for r in summaries), "Pair counts")
        self.save("reader_rows", total, source, "Raw rows in both positive excerpts")
        self.save("reader_pairs", distinct, source, "Distinct positive pairs within each file")
        require(
            all(c["negative_only_pairs"] == 0 for c in controls)
            and all(c["negated"] == c["separate_positive_retained"] for c in controls)
            and len({c["negative_pairs_sha256"] for c in controls}) == 1,
            "Negation examples must match and have separate positive evidence",
        )
        self.save("negated_pairs", controls[0]["negated"], source, "Shared negative control pairs")

    def public(self):
        main, restricted = read("public.tsv.gz"), read("coverage.tsv.gz")
        summary, inputs = load("public"), load("public_inputs")
        exact, diagnostic = load("exact"), load("coverage")
        require(
            summary["versions"]["gokit"] == load("public_replay")["gokit_version"] == VERSION,
            "Release version must match in public analysis and replay",
        )
        require(not summary["disagreements"], "Unresolved public disagreement")
        all_data = pd.concat([main, restricted], ignore_index=True)
        all_data["case"] = all_data.species + "_" + all_data.study
        require(not all_data.duplicated(["policy", "case", "GO"]).any(), "Duplicated term")
        for col in ("study_count", "study_n", "pop_count", "pop_n"):
            require(all_data[col].equals(all_data["ref_" + col]), f"Different {col}")
        delta = all_data.study_count * all_data.pop_n - all_data.study_n * all_data.pop_count
        sign = np.select([delta > 0, delta < 0], ["over", "under"], default="equal")
        require((all_data.direction == sign).all(), "Direction mismatch")
        for col in ("p", "bh"):
            x, y = all_data[col], all_data["ref_" + col]
            require(((x > 0) & (y > 0) & (x <= 1) & (y <= 1)).all(), col)
            require(((x <= 0.05) == (y <= 0.05)).all(), f"Decision mismatch for {col}")
            require(((x - y).abs() <= np.where(y >= 1e-4, 2e-12, 1e-8 * y)).all(), col)
        require(
            len(all_data) == exact["rounded_raw_matches"] == exact["rational_decision_matches"],
            "Incomplete enumeration",
        )
        for key in (
            "distinct_margins",
            "support_points",
            "max_abs_bh",
            "rational_decision_matches",
        ):
            self.save(key, exact[key], "exact.json", "Full enumeration, all policies and filters")
        self.save(
            "public", len(main), "public.tsv.gz", "Paired rows over both propagation policies"
        )
        self.save("restricted", len(restricted), "coverage.tsv.gz", "Annotated-only analysis")
        self.save(
            "public_error",
            max((main[k] - main["ref_" + k]).abs().max() for k in ("p", "bh")),
            "public.tsv.gz",
            "Maximum absolute error in raw or adjusted values",
        )
        for key in ("active_terms", "isa", "part of", "alt_ids", "obsolete_ids"):
            self.save(
                "go_" + key.replace(" ", "_"),
                inputs["ontology"][key],
                "public_inputs.json",
                "GO.db derived graph",
            )
        for key in ("original_genes", "population", "annotated", "missing_gene_ids"):
            self.save("fly_" + key, inputs["fly"][key], "public_inputs.json", "Fly " + key)
        groups = {}
        selections = {}
        records = []
        for (policy, case), frame in all_data.groupby(["policy", "case"], sort=False):
            org, sid = case.split("_")
            require(frame.pop_n.nunique() == frame.study_n.nunique() == 1, case)
            n, total = frame.study_n.iloc[0], frame.pop_n.iloc[0]
            annotated = policy == "annotated"
            counts = inputs[org]
            require(n == counts["study_annotated" if annotated else "study"][sid], case)
            require(total == counts["annotated" if annotated else "population"], case)
            hits = frame[frame.bh <= 0.05]
            stats = {
                "n": len(frame),
                "selected": len(hits),
                "zero_hits": int((frame.study_count == 0).sum()),
                "over": int((hits.direction == "over").sum()),
                "under": int((hits.direction == "under").sum()),
                "selected_groups": hits.representative.nunique(),
            }
            saved = (diagnostic if annotated else summary[policy][org])["studies"][sid]
            require(all(saved[k] == v for k, v in stats.items()), f"Summary mismatch in {case}")
            check = exact["families"]["/".join((policy, org, sid))]
            require(len(frame) == check["rows"] and len(hits) == check["selected"], case)
            selections[policy, case] = signed(hits)
            groups[policy, case] = frame
            records.append(
                dict(
                    policy=policy,
                    study=CASES[case],
                    population=total,
                    population_annotated=counts["annotated"],
                    study_size=n,
                    study_annotated=counts["study_annotated"][sid],
                    **stats,
                )
            )
        self.studies = pd.DataFrame(records)
        write(self.studies, "S1_studies")
        self.save(
            "zero_selected",
            len(main[(main.policy == "isa") & (main.study_count == 0) & (main.bh <= 0.05)]),
            "public.tsv.gz",
            "Selected primary terms with zero study hits",
        )
        for key in ("isa", "part"):
            frame = self.studies[self.studies.policy == key]
            for col in ("n", "zero_hits", "selected", "over", "under", "selected_groups"):
                self.save(
                    key + "_" + col, frame[col].sum(), "public.tsv.gz", f"{key} sum of study {col}"
                )
        self.save("studies", len(CASES), "public.tsv.gz", "Primary species–study pairs")
        self.changes = []
        for case in CASES:
            a, b = selections["isa", case], selections["part", case]
            diff = dict(both=len(a & b), isa_only=len(a - b), part_only=len(b - a))
            require(diff == summary["sensitivity"][case], "Propagation differences")
            self.changes.append({"study": CASES[case], **diff})
        self.changes = pd.DataFrame(self.changes)
        write(self.changes, "S2_edges")
        for col in ("both", "isa_only", "part_only"):
            self.save(col, self.changes[col].sum(), "public.tsv.gz", f"Signed changes {col}")
        self.primary = (
            self.studies[self.studies.policy == "isa"].set_index("study").loc[list(CASES.values())]
        )
        write(
            self.primary.reset_index()[
                [
                    "study",
                    "population",
                    "study_size",
                    "n",
                    "zero_hits",
                    "over",
                    "under",
                    "selected_groups",
                ]
            ],
            "Table1",
        )
        self.fly_comparison(groups, selections, summary)
        self.trace(groups, inputs)

    def fly_comparison(self, groups, selections, summary):
        def positive(key):
            return {go for go, sign in selections["isa", key] if sign == "over"}

        common = positive("plant_mitochondrial") & positive("yeast_mitochondrial")
        require(common == set(summary["isa"]["mitochondrial_shared_over"]), "Shared labels")
        self.save(
            "mito_shared", len(common), "public.tsv.gz", "Intersection of overrepresented IDs"
        )
        common = positive("fly_higher") & positive("fly_lower")
        require(common == {"GO:0005615"}, "Shared fly labels")
        for key in ("expanded_overlap", "expanded_union", "jaccard", "shared_over"):
            self.save(key, summary["isa"]["fly"][key], "public.json", "Fly positive sets, is_a")
        same(
            self.values["jaccard"],
            self.values["expanded_overlap"] / self.values["expanded_union"],
            "Shared ancestors",
        )
        shared = 0
        plots = []
        for sid in ("higher", "lower"):
            case = "fly_" + sid
            a, b = selections["isa", case], selections["annotated", case]
            shared += len(a & b)
            require(
                not b - a and a - b == ({("GO:0071840", "under")} if sid == "lower" else set()),
                case,
            )
            for policy in ("isa", "annotated"):
                frame = groups[policy, case]
                source = "public.tsv.gz" if policy == "isa" else "coverage.tsv.gz"
                self.save(f"{sid}_{policy}_n", int(frame.study_n.iloc[0]), source, case)
                for term in TERMS:
                    r = frame.loc[frame.GO == term].iloc[0]
                    self.save(f"{sid}_{policy}_{term[3:]}_q", r.bh, source, case + " " + term)
                    plots.append(
                        dict(
                            policy=policy,
                            study=sid,
                            GO=term,
                            name=r["name"],
                            hits=r.study_count,
                            n=r.study_n,
                            K=r.pop_count,
                            N=r.pop_n,
                            fold=(r.study_count / r.study_n) / (r.pop_count / r.pop_n),
                            p=r.p,
                            bh=r.bh,
                        )
                    )
        self.focus = pd.DataFrame(plots)
        write(self.focus, "S3_fly")
        self.save(
            "coverage_shared",
            shared,
            "coverage.tsv.gz + public.tsv.gz",
            "Intersection of signed findings across backgrounds",
        )
        self.save(
            "fly_selections",
            sum(len(selections["isa", "fly_" + sid]) for sid in ("higher", "lower")),
            "public.tsv.gz",
            "Both lists",
        )

    def trace(self, groups, inputs):
        audit = load("traceability")
        self.paths = read("paths.tsv")
        require(
            not self.paths.duplicated(["species", "study", "gene", "source"]).any(),
            "Repeated source witness",
        )
        for r in self.paths.itertuples():
            terms = r.go_path.split(" is_a ")
            require(
                terms[0] == r.source and terms[-1] == r.target and len(terms) == r.steps + 1,
                "Invalid path endpoints",
            )
        self.save("witnesses", len(self.paths), "paths.tsv", "Study, gene and source term tuples")
        evidence = self.substitution = audit["input_substitution"]
        require(
            evidence["table_before"] == evidence["table_after"]
            and evidence["before"] != evidence["after"]
            and evidence["verification"] == "rejected_changed_study",
            "Substitution result",
        )
        require(evidence["before"] == inputs["fly"]["sha256"]["higher.txt"], "Original ID list")
        self.save(
            "swap_rows",
            sum(len(groups["isa", "fly_" + s]) for s in ("higher", "lower")),
            "traceability.json + public.tsv.gz",
            "Original and changed tables have same hash",
        )
        rows = []
        for item in audit["replays"]:
            case = item["species"] + "_" + item["study"]
            witness = self.paths[
                (self.paths.study == item["study"]) & (self.paths.species == item["species"])
            ]
            require(
                witness.gene.nunique() == item["study_hits"]
                and witness[witness.steps == 0].gene.nunique() == item["direct"]
                and witness[witness.steps > 0].source.nunique() == item["nonempty_paths"],
                "Witness paths disagree with replay counts",
            )
            r = groups["isa", case].sort_values(["bh", "p", "GO"]).iloc[0]
            require(r.GO == item["term"] and r.bh == item["bh"] and r.p == item["p"], "Replay row")
            require(
                r.study_count == item["direct"] + item["inherited_only"] == item["study_hits"],
                "Replayed study count",
            )
            require(r.pop_count == item["population_hits"], "Replayed population count")
            same(r.study_n * r.pop_count / r.pop_n, item["expected"], "Expected count")
            if case.startswith("fly"):
                for field in (
                    "direct",
                    "inherited_only",
                    "expected",
                    "study_hits",
                    "population_hits",
                    "family",
                    "fold",
                    "bh",
                    "p",
                ):
                    self.save(
                        case + "_" + field, item[field], "traceability.json", case + " " + r.GO
                    )
            rows.append(
                dict(
                    case=case,
                    GO=r.GO,
                    name=r["name"],
                    study_size=r.study_n,
                    population=r.pop_n,
                    **{
                        k: item[k]
                        for k in (
                            "expected",
                            "study_hits",
                            "direct",
                            "inherited_only",
                            "population_hits",
                            "nonempty_paths",
                            "p",
                            "bh",
                        )
                    },
                )
            )
        self.replays = pd.DataFrame(rows).set_index("case").loc[list(CASES)].reset_index()
        write(self.replays, "S4_replay")
        for key in ("direct", "inherited_only", "nonempty_paths", "study_hits"):
            self.save(
                key, self.replays[key].sum(), "traceability.json", "Total for five replayed rows"
            )

    def simulation(self):
        data = read("simulation.tsv.gz")
        source = load("simulation")
        self.illustration = source["illustration"]
        saved = source["designs"]
        samples = []
        for (scenario, mode), frame in data.groupby(["scenario", "mode"], sort=False):
            stats = saved[scenario][mode]
            key = scenario + "_" + mode
            n = len(frame)
            require(n == stats["replicates"] and set(frame.replicate) == set(range(n)), key)
            positives = frame.bh_fp + frame.bh_tp
            events = int((positives > 0).sum())
            require(events == stats["any"]["events"], key)
            intervals = proportion_confint(events, n, alpha=0.05, method="wilson")
            for a, b in zip(intervals, stats["any"]["wilson95"], strict=True):
                same(a, b, key)
            out = dict(
                scenario=scenario,
                mode=mode,
                replicates=n,
                population=frame.population.iloc[0],
                study=frame.study.iloc[0],
                events=events,
                ci_low=intervals[0],
                ci_high=intervals[1],
            )
            measures = {
                "any": (positives > 0).astype(float),
                "fdr": frame.bh_fp / positives.clip(lower=1),
                "raw_fpr": frame.raw_fp / frame.tested_null,
            }
            if (frame.signals > 0).all():
                measures["power"] = frame.bh_tp / frame.signals
            for metric, vec in measures.items():
                require(vec.between(0, 1).all(), key)
                mean, se = vec.mean(), vec.sem()
                same(mean, stats[metric]["mean"], key)
                same(se, stats[metric]["mcse"], key)
                out[metric] = mean
                out[metric + "_mcse"] = se
            samples.append(out)
            if mode == "both" or scenario == "null":
                for k in (
                    "any",
                    "events",
                    "replicates",
                    "power",
                    "power_mcse",
                    "fdr",
                    "ci_low",
                    "ci_high",
                ):
                    if k in out:
                        self.save(
                            key + "_" + k, out[k], "simulation.tsv.gz", f"{scenario} {mode} {k}"
                        )
        self.paired(data)
        self.sim = pd.DataFrame(samples)
        write(self.sim, "S5_simulations")
        require(len(data) == 91000 and len(samples) == 19, "Incomplete simulation")
        self.save("simulation_rows", len(data), "simulation.tsv.gz", "Study and rule pairs")
        self.save("simulation_seed", source["seed"], "simulation.json", "Root random seed")
        null_counts = np.array([comb(6, k) * comb(6, 4 - k) for k in range(5)])
        total = comb(12, 4)
        require(null_counts.sum() == total, "Fixed margins")
        for mode in ("both", "legacy"):
            examples = source["illustration"][mode]["cases"]
            mass = 0
            for x, count in enumerate(null_counts):
                tail = null_counts[: x + 1] if x < 2 else null_counts[x:]
                if mode == "both":
                    tail = null_counts[null_counts <= count]
                same(tail.sum() / total, examples[x]["p"], "Twelve-gene example")
                mass += count if 20 * tail.sum() <= total else 0
            self.save("illustration_" + mode, mass, "simulation.json", "Rejected samples of size 4")
        self.save("illustration_total", total, "simulation.json", "Choose 4 from 12")

    def paired(self, data):
        """Compute within-replicate contrasts with Monte Carlo standard errors."""
        rows = []

        def compare(first, second, metric, a, b):
            require(len(a) == len(b) == 5000 and a.index.equals(b.index), "Unpaired replicates")
            require(a.notna().all() and b.notna().all(), "Incomplete pair")
            delta = a - b
            n = len(delta)
            same(delta.mean(), a.mean() - b.mean(), metric + " paired difference")
            rows.append(
                {
                    "first": first,
                    "second": second,
                    "metric": metric,
                    "replicates": n,
                    "first_larger": int((delta > 0).sum()),
                    "tie": int((delta == 0).sum()),
                    "second_larger": int((delta < 0).sum()),
                    "difference": delta.mean(),
                    "difference_mcse": delta.sem(),
                }
            )

        for design in ("sparse", "null", "dense"):
            raw = data[data.scenario == design].pivot(
                index="replicate", columns="mode", values="bh_fp"
            )
            require(raw.notna().all().all(), "Missing global null trial")
            found = raw.gt(0).astype(int)
            compare(design + "_legacy", design + "_both", "any", found.legacy, found.both)
        mask = (data["mode"] == "both") & data.scenario.isin(["signal", "random_loss"])
        require((data.loc[mask, "signals"] == 5).all(), "Expected five planted signals")
        power = data[mask].pivot(index="replicate", columns="scenario", values="bh_tp") / 5
        compare("signal_both", "random_loss_both", "power", power.signal, power.random_loss)
        for row in rows:
            key = str(row["first"])
            self.save(
                key + "_delta_pp",
                100 * row["difference"],
                "simulation.tsv.gz",
                "Paired difference (percentage points)",
            )
            self.save(
                key + "_se_pp",
                100 * row["difference_mcse"],
                "simulation.tsv.gz",
                "Paired Monte Carlo SE (percentage points)",
            )
        write(pd.DataFrame(rows), "S5b_paired")

    def _summarize_timings(self, records, times, record_values):
        summaries = []
        n = records["reps"]
        for (case, mode), frame in times.groupby(["case", "mode"], sort=False):
            name = f"{case}/{mode}"
            rec = records["summary"][name]
            match = records["comparisons"][name]
            require(n == len(frame) == frame.hash_seed.nunique() == frame.replicate.nunique(), name)
            require(frame.sha256.nunique() == 1 and frame.sha256.iloc[0] == match["sha256"], name)
            require(
                frame.rows.nunique() == 1 and frame.rows.iloc[0] == rec["rows"] == match["rows"],
                name,
            )
            out = dict(
                case=case, mode=mode, reps=n, rows=rec["rows"], studies=frame.n_studies.iloc[0]
            )
            for col, qstats in rec.items():
                if col in ("n", "rows"):
                    continue
                v = (
                    frame.n_studies / frame.elapsed_s
                    if col == "studies_per_s"
                    else frame[col].astype(float)
                )
                q = np.quantile(v, [0.25, 0.5, 0.75])
                for label, value in zip(("q1", "median", "q3"), q, strict=True):
                    same(value, qstats[label], name + " " + col + " " + label)
                    out[col + "_" + label] = value
                if record_values and col in {"elapsed_s", "peak_mib"}:
                    self.save(
                        "_".join((case, mode, col)),
                        q[1],
                        "performance.tsv",
                        name + " median " + col,
                    )
                    if col == "elapsed_s" and mode in ("items", "goatools"):
                        for label, index in (("q1", 0), ("q3", 2)):
                            self.save(
                                "_".join((case, mode, col, label)),
                                q[index],
                                "performance.tsv",
                                name + " " + col + " " + label,
                            )
            summaries.append(out)
        require(len(summaries) == len(records["summary"]), "All timing groups")
        return pd.DataFrame(summaries).sort_values(["case", "mode"])

    def timings(self):
        records = load("performance")
        times = read("performance.tsv")
        self.times = times
        self.perf = self._summarize_timings(records, times, True)
        n = records["reps"]
        write(self.perf, "S6_performance")
        self.save("timings", len(times), "performance.tsv", "Fresh processes")
        cli = times[times["mode"].isin(["cold", "warm"])]
        longest = cli.loc[cli.elapsed_s.idxmax()]
        for name in ("elapsed_s", "cpu_s"):
            self.save(
                "longest_cli_" + name,
                longest[name],
                "performance.tsv",
                "Longest CLI trial by elapsed time, " + longest["case"] + "/" + longest["mode"],
            )
        self.save("conditions", len(self.perf), "performance.tsv", "Distinct workload–mode pairs")
        self.save("reps", n, "performance.tsv", "Replicates per workload–mode pair")
        cache = self.perf.pivot(index="case", columns="mode", values="elapsed_s_median")
        self.save(
            "slower",
            (cache.warm > cache.cold).sum(),
            "performance.tsv",
            "Median warm cache slower than median cold",
        )
        self.save("cache_pairs", cache.cold.count(), "performance.tsv", "Paired CLI workloads")
        for key in ("processor", "revision", "python"):
            self.save("timing_" + key, records[key], "performance.json", "Host metadata")
        cases = []
        for name, inputs in records["cases"].items():
            row = {"case": name, **{k: v for k, v in inputs.items() if "sha256" not in k}}
            cases.append(row)
        write(pd.DataFrame(cases), "S7_workloads")
        self.replications(records, times)

    def replications(self, primary, times):
        """Keep the full trial series separate and confirm their comparability."""
        metadata = (
            "cases",
            "comparisons",
            "reps",
            "order_seed",
            "one_thread",
            "processor",
            "python",
            "upstream",
        )
        require(primary["versions"]["gokit"] == VERSION, "Wrong release in timing record")
        require(primary["revision"] == PIN["package_revision"], "Wrong release revision")
        design = ["case", "mode", "replicate", "order", "hash_seed", "n_studies", "rows", "sha256"]
        history = []
        trials = 0
        for label in ("initial", "review", "development", "release"):
            if label == "release":
                machine, frame, summary = primary, times, self.perf
            else:
                folder = INPUT.parent / "replication" / label
                machine = json.loads((folder / "performance.json").read_text())
                frame = read(folder / "performance.tsv")
                require(
                    machine["versions"] == dict(primary["versions"], gokit="0.2.0.dev0"),
                    f"Unexpected package versions in {label}",
                )
                for item in metadata:
                    require(machine[item] == primary[item], f"Different {item} for {label}")
                require(frame[design].equals(times[design]), f"Different design for {label}")
                summary = self._summarize_timings(machine, frame, False)
            history.append(summary.assign(series=label, revision=machine["revision"]))
            trials += len(frame)
        all_runs = pd.concat(history, ignore_index=True)
        require(all_runs.revision.nunique() == 4, "Four separate timing revisions required")
        columns = [
            "series",
            "revision",
            "case",
            "mode",
            "reps",
            "rows",
            "studies",
            "elapsed_s_q1",
            "elapsed_s_median",
            "elapsed_s_q3",
            "peak_mib_q1",
            "peak_mib_median",
            "peak_mib_q3",
            "studies_per_s_median",
            "load_1m_median",
        ]
        write(all_runs[columns], "S8_replication")
        source = "performance.tsv + ../replication/*/performance.tsv"
        self.save("series_count", len(history), source, "Distinct timing series")
        self.save("processes", trials, source, "Measured processes across revisions")
        medians = all_runs.pivot(
            index=["series", "case"], columns="mode", values="elapsed_s_median"
        )
        paired = medians.dropna(subset=["warm", "cold"])
        signs = (paired.warm > paired.cold).groupby("case").nunique()
        self.save(
            "cache_reversals",
            (signs > 1).sum(),
            source,
            "Cases where a saved cache had a higher median in some series only",
        )
        api = medians.dropna(subset=["items", "goatools"])
        self.save("api_pairs", len(api), source, "Membership-returning API comparisons")
        self.save(
            "api_lower",
            (api["items"] < api.goatools).sum(),
            source,
            "Matched membership API comparisons with lower gokit median",
        )

    def build(self):
        self.numeric()
        self.readers()
        self.public()
        self.simulation()
        self.timings()
        OUTPUT.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(self.claims).to_csv(
            OUTPUT / "claims.tsv", sep="\t", index=False, lineterminator="\n"
        )
        print(f"Verified {len(self.values)} source quantities and derived values")
        return self


if __name__ == "__main__":
    Evidence().build()
