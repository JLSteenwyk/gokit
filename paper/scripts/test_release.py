"""Check the preprint pin against an unmodified tree and deliberately changed copies."""

import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import release
import reproduce


class ReleaseChecks(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.temp = Path(directory.name)

    def test_package_pin(self):
        release.verify_sources()
        for name in release.PIN["source_files"]:
            dest = self.temp / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(release.ROOT / name, dest)
        release.verify_sources(self.temp)
        with (self.temp / "src/gokit/__init__.py").open("ab") as handle:
            handle.write(b"\n")
        with self.assertRaisesRegex(ValueError, "Content differs"):
            release.verify_sources(self.temp)

    def test_module_inventory(self):
        with patch.object(Path, "rglob", return_value=[release.ROOT / "src/gokit/extra.py"]):
            with self.assertRaisesRegex(ValueError, "module inventory"):
                release.verify_sources()

    def test_release_observations(self):
        reproduce.verify_transition()
        saved = self.temp / "observations"
        shutil.copytree(reproduce.RECORDS, saved)
        with patch.object(reproduce, "RECORDS", saved):
            with (saved / "fisher.tsv").open("ab") as handle:
                handle.write(b"\n")
            with self.assertRaisesRegex(ValueError, "observations changed"):
                reproduce.verify_transition()

    def test_release_comparison(self):
        folder = Path("replication") / release.TAG
        copied = self.temp / folder
        copied.mkdir(parents=True)
        report = (reproduce.BENCHMARKS / folder / "version_check.tsv").read_text()
        (copied / "version_check.tsv").write_text(
            report.replace("software version only", "identical", 1)
        )
        with patch.object(reproduce, "BENCHMARKS", self.temp):
            with self.assertRaisesRegex(ValueError, "Unexpected release change"):
                reproduce.verify_transition()
