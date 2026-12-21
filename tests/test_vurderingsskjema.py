"""Exercise the assignment and import boundaries with fictional selection rows."""

import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import vurderingsskjema as sheets
    from forskningsdata import read_json
    from utvalgstabell import read_rows


def example():
    log = read_json(SKILL / "assets/litteraturutvalg.json")
    for i, stage in ((1, "screen"), (2, "screen"), (5, "full_text")):
        row = log["records"][i]
        row["status"] = "pending_" + stage
        row.pop("reason")
        row.pop("location", None)
    return log


class Assignments(unittest.TestCase):
    def test_assign_only_pending_rows_and_never_disclose_previous_notes(self):
        log = example()
        log["records"][1].update(note="Private", title="=2+2")
        before = deepcopy(log)
        self.assertEqual(list(sheets.tasks(log, "full_text")), ["B2"])
        screen = sheets.tasks(log, "screen")
        self.assertEqual(list(screen), ["A2", "A3"])
        with TemporaryDirectory() as d:
            path = Path(d) / "reader.csv"
            for delimiter in ("semicolon", "comma"):
                path.write_bytes(sheets.template(screen, delimiter))
                self.assertNotIn(b"Private", path.read_bytes())
                rows = list(read_rows(path, sheets.COLUMNS))
                self.assertEqual(rows[0][1]["title"], "'=2+2")
                self.assertTrue(all(row[key] == "" for _, row in rows for key in sheets.FIELDS))
        self.assertEqual(log, before)

    def test_context_follows_identifiers_across_sorting_and_changes_with_criteria_or_record(self):
        log = example()
        initial = sheets.tasks(log, "screen")
        log["records"].reverse()
        self.assertEqual(sheets.tasks(log, "screen"), initial)
        log["records"][-2]["DOI"] = "10.0000/revised"
        changed = sheets.tasks(log, "screen")
        self.assertNotEqual(changed["A2"].version, initial["A2"].version)
        self.assertEqual(changed["A3"], initial["A3"])
        log["criteria"] += " Revised scope."
        self.assertNotEqual(sheets.tasks(log, "screen")["A3"].version, initial["A3"].version)

    def test_no_invented_work_when_a_stage_is_done(self):
        for stage in ("screen", "full_text", "other"):
            with self.assertRaises(ValueError):
                sheets.tasks(read_json(SKILL / "assets/litteraturutvalg.json"), stage)
