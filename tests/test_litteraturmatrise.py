"""Keep evidence extraction at the correct study, report and measurement level."""

import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import litteraturmatrise as matrix
    from forskningsdata import read_json
    from utvalgstabell import read_rows


class Matrix(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "matrix.csv"
        self.log = read_json(SKILL / "assets/litteraturutvalg.json")

    def sample(self):
        content, report = matrix.template(self.log)
        self.path.write_bytes(content)
        return [row for _, row in read_rows(self.path, matrix.COLUMNS)], report

    def test_study_report_pairs_are_the_rows_and_metadata_stays_private(self):
        self.log["records"][0].update(study_ids=["kurs1", "kurs2"], note="Private")
        original = deepcopy(self.log)
        rows, report = self.sample()
        self.assertEqual(report, {"rows": 3, "studies": 2, "reports": 2, "selection_checks": 0})
        self.assertEqual([(r["study_id"], r["report_id"]) for r in rows],
                         [("kurs1", "A1"), ("kurs1", "B3"), ("kurs2", "A1")])
        self.assertEqual(len({row["version"] for row in rows}), 3)
        self.assertNotIn("Private", str(rows))
        self.assertTrue(all(row[field] == "" for field in matrix.FIELDS for row in rows))
        self.assertEqual(self.log, original)

    def test_partial_selections_are_visible_and_empty_selections_create_no_fake_rows(self):
        self.log["searches"][0]["hits"] += 1
        self.assertEqual(self.sample()[1]["selection_checks"], 1)
        self.log["records"].clear()
        with self.assertRaisesRegex(ValueError, "No included"):
            matrix.template(self.log)
