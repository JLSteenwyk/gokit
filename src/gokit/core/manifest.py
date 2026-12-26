"""Run manifest helpers."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import tempfile
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from gokit import __version__


@dataclass
class InputFile:
    label: str
    path: str
    sha256: str
    size_bytes: int


@dataclass
class RunManifest:
    schema_version: str
    command: str
    created_at_utc: str
    gokit_version: str
    python_version: str
    platform: str
    seed: int | None
    alpha: float
    method: str
    namespace: str
    relationships: list[str]
    out_formats: list[str]
    inputs: list[InputFile]
    notes: str
    argv: list[str] = field(default_factory=list)
    revision: str | None = None
    source_modified: bool | None = None
    dependencies: dict[str, str] = field(default_factory=dict)
    settings: dict = field(default_factory=dict)
    diagnostics: dict = field(default_factory=dict)
    ontology: dict = field(default_factory=dict)
    family_sizes: dict[str, int] = field(default_factory=dict)
    outputs: list[InputFile] = field(default_factory=list)
    dry_run: bool = False
    path_base: str = "manifest_directory"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def build_input_files(
    named_paths: Iterable[tuple[str, Path]], base: Path | None = None
) -> list[InputFile]:
    records: list[InputFile] = []
    for label, path in named_paths:
        records.append(
            InputFile(
                label=label,
                path=os.path.relpath(path, base) if base is not None else str(path),
                sha256=sha256_file(path),
                size_bytes=path.stat().st_size,
            )
        )
    return records


def write_manifest(path: Path, manifest: RunManifest) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = asdict(manifest)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        temp = Path(handle.name)
        try:
            json.dump(payload, handle, indent=2, sort_keys=True, allow_nan=False)
            handle.write("\n")
            handle.close()
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def _source_revision() -> tuple[str | None, bool | None]:
    # An installed wheel can be run inside a completely unrelated Git repository.
    root = Path(__file__).resolve().parents[3]
    if not (root / ".git").exists() or not (root / "src" / "gokit").is_dir():
        return None, None
    try:

        def read(*args):
            return subprocess.check_output(
                ["git", *args], text=True, cwd=root, stderr=subprocess.DEVNULL, timeout=5
            ).strip()

        return read("rev-parse", "HEAD"), bool(
            read("status", "--porcelain", "--", "src", "pyproject.toml")
        )
    except (OSError, subprocess.SubprocessError):
        return None, None


def _dependencies() -> dict[str, str]:
    versions = {}
    for package in ("matplotlib", "networkx", "pypubfigs", "pyarrow", "numpy"):
        try:
            versions[package] = version(package)
        except PackageNotFoundError:
            continue
    return versions


def now_utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def runtime_platform() -> str:
    return f"{platform.system()} {platform.release()}"


def runtime_python() -> str:
    return platform.python_version()


def default_manifest(
    *,
    command: str,
    seed: int | None,
    alpha: float,
    method: str,
    namespace: str,
    relationships: list[str],
    out_formats: list[str],
    input_files: list[InputFile],
    notes: str,
) -> RunManifest:
    revision, modified = _source_revision()
    return RunManifest(
        schema_version="2",
        revision=revision,
        source_modified=modified,
        dependencies=_dependencies(),
        command=command,
        created_at_utc=now_utc_iso(),
        gokit_version=__version__,
        python_version=runtime_python(),
        platform=runtime_platform(),
        seed=seed,
        alpha=alpha,
        method=method,
        namespace=namespace,
        relationships=relationships,
        out_formats=out_formats,
        inputs=input_files,
        notes=notes,
    )
