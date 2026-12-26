"""Stage a run beside its destinations and record each emitted file."""

from __future__ import annotations

from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory


class OutputSet:
    """Avoid replacing earlier results if a writer fails. Install the manifest last."""

    def __init__(self, stack: ExitStack, inputs: list[Path], manifest: Path):
        self.stack = stack
        self.used = {path.resolve() for path in inputs}
        self._check(manifest)
        self.destinations: dict[str, Path] = {}
        self.staging: dict[Path, Path] = {}

    def _check(self, path: Path):
        key = path.resolve()
        if key in self.used or path.is_dir():
            raise ValueError(f"Conflicting input or output path: {path}")
        self.used.add(key)

    def path(self, label: str, destination: Path) -> Path:
        self._check(destination)
        if label in self.destinations:
            raise ValueError(f"Duplicate output label {label}")
        self.destinations[label] = destination
        parent = destination.parent
        if parent not in self.staging:
            parent.mkdir(parents=True, exist_ok=True)
            self.staging[parent] = Path(self.stack.enter_context(TemporaryDirectory(dir=parent)))
        return self.staging[parent] / destination.name

    def install(self) -> None:
        for dest in self.destinations.values():
            (self.staging[dest.parent] / dest.name).replace(dest)
