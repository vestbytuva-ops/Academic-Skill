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
    from utvalgstabell import csv_bytes, read_rows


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

    def loaded(self, rows):
        self.path.write_bytes(csv_bytes(matrix.COLUMNS, rows))
        return matrix.observations(self.path, matrix.index(self.log)[1])

    def test_measured_zero_remains_distinct_from_unavailable_or_qualitative_results(self):
        row = self.sample()[0][0]
        rows = [dict(row, status="count", numerator="0", denominator="14"),
                dict(row, status="text", finding="Mixed experiences"),
                *(dict(row, status=status) for status in ("not_measured", "not_reported", "unclear", ""))]
        parsed = self.loaded(rows)
        self.assertEqual(parsed[0].count, (0, 14))
        self.assertTrue(all(r.count is None for r in parsed[1:]))
        self.assertEqual([r.fields["status"] for r in parsed], [r["status"] for r in rows])

    def test_impossible_counts_and_incompatible_fields_are_never_repaired_silently(self):
        row = self.sample()[0][0]
        counts = [dict(status="count", numerator=a, denominator=b) for a, b in (
            ("1", ""), ("0", "0"), ("2", "1"), ("1.5", "2"), ("-1", "2"), ("2", "1,000"))]
        for edits in [*counts, dict(status="unknown"), dict(status="not_reported", numerator="0"),
                      dict(status="not_measured", finding="None"), dict(status="text"), dict(claim_id="A B")]:
            with self.subTest(edits=edits), self.assertRaisesRegex(ValueError, "Row 2"):
                self.loaded([{**row, **edits}])

    def test_rekeyed_excluded_and_stale_rows_are_refused(self):
        row = self.sample()[0][0]
        for edits in ({"title": "Private"}, {"report_id": "B2"}, {"study_id": "S2"}, {"version": "old"}):
            with self.assertRaises(ValueError) as error:
                self.loaded([{**row, **edits}])
            self.assertNotIn("Private", str(error.exception))
        self.log["criteria"] += " Changed"
        with self.assertRaisesRegex(ValueError, "source changed"):
            self.loaded([row])
