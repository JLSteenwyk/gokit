"""Verify the files that identify the preprint software, independently of a live registry."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PIN = json.loads((ROOT / "paper/results/release.json").read_text(encoding="utf-8"))
VERSION = PIN["version"]
TAG = PIN["tag"]
SOURCE = f"gokit-{VERSION}.tar.gz"
SOURCE_HASH = PIN["distributions"][SOURCE]


def check(path: Path, expected: str):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Content differs from {TAG}: {path}")


def verify_sources(root=ROOT):
    if TAG != f"v{VERSION}" or f'version: "{VERSION}"' not in (root / "CITATION.cff").read_text():
        raise ValueError("Release tag, citation and package version must agree")
    for name, digest in PIN["source_files"].items():
        check(root / name, digest)
    files = {p.relative_to(root).as_posix() for p in (root / "src/gokit").rglob("*.py")}
    if files != {name for name in PIN["source_files"] if name.startswith("src/gokit/")}:
        raise ValueError("Unexpected module inventory")


def verify_installation():
    import gokit

    if version("gokit") != VERSION or gokit.__version__ != VERSION:
        raise ValueError(f"Install gokit {VERSION} before reconstructing the paper")
    for name, digest in PIN["source_files"].items():
        if name.startswith("src/gokit/"):
            check(Path(gokit.__file__).parent / name.removeprefix("src/gokit/"), digest)


def verify_tag():
    """The preprint may be committed after the package build. Match all release inputs."""
    subprocess.run(
        ["git", "diff", "--exit-code", PIN["package_revision"], TAG, "--", *PIN["source_files"]],
        cwd=ROOT,
        check=True,
    )
    for name, expected in PIN["source_files"].items():
        contents = subprocess.check_output(["git", "show", f"{TAG}:{name}"], cwd=ROOT)
        if hashlib.sha256(contents).hexdigest() != expected:
            raise ValueError(f"Tagged copy differs: {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, help="directory containing the source and wheel")
    parser.add_argument("--installed", action="store_true", help="also verify the installation")
    parser.add_argument("--tag", action="store_true", help="also check local Git history")
    args = parser.parse_args()
    verify_sources()
    if args.installed:
        verify_installation()
    if args.tag:
        verify_tag()
    if args.dist:
        for name, digest in PIN["distributions"].items():
            check(args.dist / name, digest)
    print(f"Verified gokit {TAG}, {len(PIN['source_files'])} source files and requested checks.")


if __name__ == "__main__":
    main()
