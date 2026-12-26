"""Post hoc fly sensitivity analysis retaining only genes with usable annotations."""

from collections import defaultdict

from benchlib import ALPHA, GO, RESULTS, WORK, read_table, save_json, table
from goatools.obo_parser import GODag
from run_public import CACHE, HEADER, POLICIES, compare, public_cli, reference, sources

from gokit.core.inputs import InputSettings, prepare_inputs


def main():
    files = sources("fly")
    dag = GODag(str(GO), optional_attrs={"relationship"}, prt=None)
    keep = set()
    for line in files["association"].read_text().splitlines():
        gene, terms = line.split("\t")
        if any(t in dag for t in terms.split(";")):
            keep.add(gene)
    root = WORK / "annotated"
    root.mkdir(parents=True, exist_ok=True)
    output = {"studies": {}}
    for label in ("population", "study:higher", "study:lower"):
        orig = set(files[label].read_text().splitlines())
        eligible = orig & keep
        if not eligible or eligible == orig:
            raise ValueError(f"Unexpected coverage in {label}")
        output[label] = {"original": len(orig), "retained": len(eligible)}
        files[label] = root / files[label].name
        files[label].write_text("".join(g + "\n" for g in sorted(eligible)))
    files["studies"] = root / "studies.tsv"
    files["studies"].write_text(sources("fly")["studies"].read_text())
    policy = POLICIES["isa"]
    prefix = public_cli("fly", files, "annotated", policy)
    run = prepare_inputs(
        files, InputSettings(assoc_format="id2gos", id_type="str", relationships=policy), CACHE
    )
    excluded, ref = reference(files, dag, run, policy)
    if excluded or set(run.direct) != run.runner.population_genes:
        raise ValueError("Incomplete mapping after filtering")
    groups = {r["GO"]: r["representative"] for r in read_table(prefix / "term_groups.tsv")}
    records, primary = defaultdict(dict), defaultdict(dict)
    for row in read_table(prefix / "all_studies.tsv"):
        records[row["study_id"]][row["GO"]] = row
    for row in read_table(RESULTS / "public.tsv.gz"):
        if row["species"] == "fly" and row["policy"] == "isa":
            primary[row["study"]][row["GO"]] = row
    failures = []
    with table(RESULTS / "coverage.tsv.gz", HEADER) as writer:
        for sid, genes in run.studies.items():
            summary, selected = compare(
                "fly",
                "annotated",
                sid,
                records[sid],
                ref.run_study(genes, log=None),
                groups,
                writer,
                failures,
            )
            original = primary[sid]
            if original.keys() != records[sid].keys():
                raise ValueError("Coverage filter changed the hypothesis family")
            for term, old in original.items():
                for field in ("study_count", "pop_count"):
                    if old[field] != records[sid][term][field]:
                        raise ValueError(f"Unexpected count change at {term}")
            hits = {
                (t, row["direction"]) for t, row in original.items() if float(row["bh"]) <= ALPHA
            }
            summary.update(
                retained=len(hits & selected),
                lost=len(hits - selected),
                gained=len(selected - hits),
            )
            summary["terms"] = {
                t: {k: float(records[sid][t][k]) for k in ("p_uncorrected", "p_adjusted")}
                for t in ("GO:0032991", "GO:0005615")
            }
            output["studies"][sid] = summary
    if failures:
        raise ValueError(failures[:3])
    save_json(RESULTS / "coverage.json", output)


if __name__ == "__main__":
    main()
