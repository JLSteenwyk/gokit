"""Read one gene ID per line and study lists with stable, unique names."""

from __future__ import annotations

from pathlib import Path


def read_genes(path: Path) -> tuple[set[str], int]:
    genes: set[str] = set()
    duplicates = 0
    with path.open(encoding="utf-8-sig") as handle:
        for number, raw in enumerate(handle, 1):
            gene = raw.strip()
            if not gene or gene.startswith("#"):
                continue
            if len(gene.split()) != 1:
                raise ValueError(f"{path} line {number}: expected a single gene ID")
            if gene in genes:
                duplicates += 1
            genes.add(gene)
    if not genes:
        raise ValueError(f"No gene IDs in {path}")
    return genes, duplicates


def read_gene_set(path: Path) -> set[str]:
    return read_genes(path)[0]


def read_study_manifest(path: Path) -> list[tuple[str, Path]]:
    """Paths relative to the list are preferred. Retain old cwd paths when unambiguous."""
    rows = []
    seen = set()
    with path.open(encoding="utf-8-sig") as handle:
        for lineno, raw in enumerate(handle, 1):
            if not raw.strip() or raw.lstrip().startswith("#"):
                continue
            parts = [p.strip() for p in raw.rstrip("\r\n").split("\t")]
            if len(parts) > 2 or not all(parts):
                raise ValueError(f"{path} line {lineno}: expected [study ID and tab] then path")
            source = Path(parts[-1])
            name = parts[0] if len(parts) == 2 else source.stem
            if name in {"", ".", ".."} or any(c in name for c in "/\\"):
                raise ValueError(f"Bad study ID on line {lineno} of {path}")
            if name in seen:
                raise ValueError(f"Duplicate study ID {name} in {path}")
            seen.add(name)
            if not source.is_absolute():
                sibling = path.parent / source
                if sibling.is_file() and source.is_file() and not sibling.samefile(source):
                    raise ValueError(f"Ambiguous study path {source}. Use an absolute path.")
                if sibling.is_file() or not source.is_file():
                    source = sibling
            rows.append((name, source))
    if not rows:
        raise ValueError(f"No studies in {path}")
    return rows
