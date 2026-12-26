#!/usr/bin/env bash
# From the project root after installation. No external input is required.
set -euo pipefail
d=examples/mini
out="${1:-benchmark_results/tutorial}"
mkdir -p "$out"
common=(--population "$d/population.txt" --assoc "$d/positive.tsv"
        --obo "$d/toy.obo" --relationships is_a,part_of --cache-dir "$out/cache")
gokit validate --studies "$d/studies.tsv" "${common[@]}" --json > "$out/coverage.json"
gokit enrich --study "$d/a.txt" "${common[@]}" --out "$out/single"
gokit enrich --studies "$d/studies.tsv" "${common[@]}" --out "$out/batch" \
    --compare-terms --group-identical --compare-semantic --semantic-min-padjsig 0.05 --cluster-studies
gokit explain --run "$out/batch" --study-id set_a --go-id GO:9900001 --json \
    > "$out/assembly.json"
gokit report --run "$out/batch"
gokit plot --input "$out/batch/all_studies.tsv" --kind study-heatmap \
    --out "$out/studies.pdf"
gokit plot --input "$out/batch/all_studies.tsv" --kind study-heatmap \
    --out "$out/studies.png"
gokit plot --input "$out/batch/semantic_similarity.tsv" --kind semantic-network \
    --out "$out/network.svg" --min-similarity 0.1
