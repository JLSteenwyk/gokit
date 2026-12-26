"""Test the narrow reference-only exception with complete and corrupted records."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from semantic_check import compare_sweeps, inspect

BENCH = Path(__file__).resolve().parents[2] / "benchmarks"
RECORDS = BENCH / "results"


class SeedChecks(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.report = self.root / "drift.tsv"

    def test_recorded_drift(self):
        self.assertEqual(compare_sweeps(RECORDS, RECORDS, self.report), 0)
        for name in ("semantic_seeds.tsv", "semantic_seeds.json"):
            shutil.copyfile(BENCH / "replication/seed_zero" / name, self.root / name)
        shutil.copyfile(RECORDS / "semantic.tsv", self.root / "semantic.tsv")
        self.assertEqual(compare_sweeps(RECORDS, self.root, self.report), 6)

    def test_damaged_summary_or_rows(self):
        for name in ("semantic.tsv", "semantic_seeds.tsv", "semantic_seeds.json"):
            shutil.copyfile(RECORDS / name, self.root / name)
        summary = self.root / "semantic_seeds.json"
        obj = json.loads(summary.read_text())
        obj["0"]["reference_changes"] += 1
        summary.write_text(json.dumps(obj))
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            inspect(self.root)
        rows = self.root / "semantic_seeds.tsv"
        rows.write_text(rows.read_text().replace("1.0\t1.0\t0.0", "1.0\t1.0\t0.2", 1))
        with self.assertRaisesRegex(ValueError, "Inconsistent"):
            inspect(self.root)

    def test_other_changes_fail(self):
        for seed, method, altered in [
            ("0", "wang", ("0.9", "1.0")),
            ("0", "lin", ("1.0", "0.9999999999999999")),
            ("437", "wang", ("1.0", "0.9999999999999999")),
            ("99", "wang_part_of", ("1.0", "0.99999999")),
        ]:
            with self.subTest(seed=seed, method=method, altered=altered):
                key = (method, "4", "4")
                prior = {s: {key: ("1.0", "1.0")} for s in ("437", "0", "99")}
                fresh = {**prior, seed: {key: altered}}
                with patch("semantic_check.inspect", side_effect=[prior, fresh]):
                    with self.assertRaisesRegex(ValueError, "Changed"):
                        compare_sweeps(RECORDS, self.root, self.report)
