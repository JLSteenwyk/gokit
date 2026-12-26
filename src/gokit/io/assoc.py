"""Read positive, unique object–GO memberships and audit rejected annotations."""

from __future__ import annotations

import gzip
import re
import warnings
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import TextIO

_GO_RE = re.compile(r"GO:[0-9]{7}")
_HEADER = re.compile(r"!(gaf|gpa|gpad)-version:\s*(\S+)", re.I)


class UnsupportedAssociationFormatError(ValueError):
    """The supplied data cannot be read under the requested schema."""


@dataclass
class AssociationData:
    format: str
    version: str | None = None
    mapping: dict[str, set[str]] = field(default_factory=dict)
    counts: Counter[str] = field(default_factory=Counter)
    ambiguous_local_ids: set[str] = field(default_factory=set)
    invalid_lines: list[int] = field(default_factory=list)
    metadata: dict[str, str] = field(default_factory=dict)

    def malformed(self, lineno: int) -> None:
        self.counts["malformed"] += 1
        if len(self.invalid_lines) < 5:
            self.invalid_lines.append(lineno)


def _open(path: Path) -> TextIO:
    if path.suffix.lower() == ".gz":
        return gzip.open(path, "rt", encoding="utf-8-sig")
    return path.open(encoding="utf-8-sig")


def _detect_assoc_format(path: Path) -> str:
    name = path.name.lower().removesuffix(".gz")
    with _open(path) as handle:
        for line in handle:
            if line.lower().startswith("!gaf-version"):
                return "gaf"
            if line.lower().startswith(("!gpa-version", "!gpad-version")):
                return "gpad"
            if line.lower().startswith("#tax_id") and "go_id" in line.lower():
                return "gene2go"
            if not line.strip() or line.startswith(("#", "!")):
                continue
            if name.endswith(".gaf"):
                return "gaf"
            if name.endswith((".gpad", ".gpa")):
                return "gpad"
            cols = line.rstrip("\r\n").split("\t")
            if (
                len(cols) >= 3
                and cols[0].isdigit()
                and cols[1].isdigit()
                and _GO_RE.fullmatch(cols[2])
            ):
                return "gene2go"
            # A wide tab-delimited GO list also has GO IDs in columns 4 and 5.
            if len(cols) >= 2 and all(
                _GO_RE.fullmatch(term) for field in cols[1:] for term in re.split("[;,]", field)
            ):
                return "id2gos"
            if len(cols) >= 7 and _GO_RE.fullmatch(cols[4]):
                return "gaf"
            if len(cols) >= 6 and _GO_RE.fullmatch(cols[3]):
                return "gpad"
            break
    return "id2gos"


def _set_version(result: AssociationData, header: str, version: str) -> None:
    fmt = "gaf" if header == "gaf" else "gpad"
    supported = {"gaf": {"2.0", "2.1", "2.2"}, "gpad": {"1.0", "1.1", "1.2", "2.0"}}
    if result.format != fmt or version not in supported[fmt]:
        raise UnsupportedAssociationFormatError(
            f"Unexpected {fmt} version {version!r} for --assoc-format {result.format}"
        )
    if result.version not in (None, version) or result.counts["rows"]:
        raise ValueError("Conflicting or late association version header")
    result.version = version


def _fields(
    cols: list[str], result: AssociationData, style: str, legacy: bool
) -> tuple[str, str, str, str, str | None] | None:
    """Return gene, term, qualifier, evidence and any stripped database prefix."""
    fmt = result.format
    if fmt == "gene2go":
        if len(cols) < 3 or not cols[0].isdigit() or not cols[1].isdigit():
            return None
        return (
            cols[1],
            cols[2],
            cols[4] if len(cols) > 4 else "",
            cols[3] if len(cols) > 3 else "",
            None,
        )
    if fmt == "gaf":
        if len(cols) < 7:
            return None
        db, obj, _, rel, term, _, evidence = cols[:7]
    else:
        if len(cols) < 6:
            return None
        first, second, rel, term, _, evidence = cols[:6]
        # Historical gokit examples used !gpa-version: 2.0 on split 1.x rows.
        compat = legacy and result.version == "2.0" and ":" not in first
        combined = result.version == "2.0" if result.version else ":" in first
        if combined and not compat:
            db, _, obj = first.partition(":")
            if second not in ("", "NOT") or not rel:
                return None
            rel = second
            if style == "default":
                style = "qualified"
        else:
            if not first or ":" in first or second == "NOT":
                return None
            db, obj = first, second
            if compat:
                result.counts["legacy_split"] += 1
    if not db or not obj or not evidence:
        return None
    gene = f"{db}:{obj}" if style == "qualified" else obj
    return gene, term, rel, evidence, (None if style == "qualified" else db)


def load_associations(
    path: Path,
    assoc_format: str = "auto",
    *,
    include_evidence: set[str] | None = None,
    exclude_evidence: set[str] | None = None,
    id_style: str = "default",
) -> AssociationData:
    """Read tabular or whitespace associations. Evidence codes match the source vocabulary."""
    fmt = _detect_assoc_format(path) if assoc_format == "auto" else assoc_format
    if fmt not in {"id2gos", "gaf", "gpad", "gene2go"}:
        raise UnsupportedAssociationFormatError(f"Unknown association format {fmt!r}")
    include, exclude = include_evidence or set(), exclude_evidence or set()
    if include & exclude:
        raise ValueError("Do not include and exclude the same evidence code")
    if fmt == "id2gos" and (include or exclude):
        raise ValueError("id2gos does not record evidence codes")
    if id_style not in {"default", "qualified", "local"}:
        raise ValueError(f"Unknown association ID style {id_style!r}")
    if id_style != "default" and fmt not in {"gaf", "gpad"}:
        raise ValueError("Association ID style applies only to GAF and GPAD")
    result = AssociationData(fmt)
    local_databases: dict[str, str] = {}
    legacy = False
    with _open(path) as handle:
        for lineno, raw in enumerate(handle, 1):
            if not raw.strip() or raw.startswith("#"):
                continue
            if raw.startswith("!"):
                if m := _HEADER.match(raw):
                    legacy = m[1].lower() == "gpa"
                    _set_version(result, m[1].lower(), m[2])
                key, _, value = raw[1:].partition(":")
                if key in {
                    "date-generated",
                    "generated-by",
                    "go-version",
                    "project-release",
                    "date",
                    "version",
                    "gaf-version",
                    "gpad-version",
                    "gpa-version",
                }:
                    result.metadata[key] = value.strip()
                continue
            result.counts["rows"] += 1
            if fmt == "id2gos":
                parts = raw.partition("#")[0].split()
                tokens = [g for field in parts[1:] for g in re.split("[;,]", field) if g]
                if not tokens or not all(_GO_RE.fullmatch(g) for g in tokens):
                    result.malformed(lineno)
                    continue
                gene = parts[0]
            else:
                cols = [c.strip() for c in raw.rstrip("\r\n").split("\t")]
                fields = _fields(cols, result, id_style, legacy)
                if fields is None or not _GO_RE.fullmatch(fields[1]):
                    result.malformed(lineno)
                    continue
                gene, term, qualifier, evidence, database = fields
                if "NOT" in re.split(r"[\s|,;]+", qualifier.upper()):
                    result.counts["negated"] += 1
                    continue
                if (include and evidence not in include) or evidence in exclude:
                    result.counts["filtered"] += 1
                    continue
                # Only positive, retained records can conflate object identifiers.
                if database and local_databases.setdefault(gene, database) != database:
                    result.ambiguous_local_ids.add(gene)
                tokens = [term]
            terms = result.mapping.setdefault(gene, set())
            for goid in tokens:
                if goid in terms:
                    result.counts["duplicates"] += 1
                terms.add(goid)
    return result


def read_associations(path: Path, assoc_format: str) -> dict[str, set[str]]:
    data = load_associations(path, assoc_format)
    if data.ambiguous_local_ids:
        warnings.warn(
            "Local IDs occur in multiple databases. Use load_associations with "
            "id_style='qualified' and corresponding population IDs.",
            UserWarning,
            stacklevel=2,
        )
    return data.mapping


def read_id2gos(path: Path) -> dict[str, set[str]]:
    return read_associations(path, "id2gos")


def read_gaf(path: Path) -> dict[str, set[str]]:
    return read_associations(path, "gaf")


def read_gpad(path: Path) -> dict[str, set[str]]:
    return read_associations(path, "gpad")


def read_gene2go(path: Path) -> dict[str, set[str]]:
    return read_associations(path, "gene2go")
