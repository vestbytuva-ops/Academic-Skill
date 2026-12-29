"""Drafting a search must never create an executed search."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills" / "academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import sokeplan


class SearchPlan(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((SKILL / "assets/research/plan.json").read_text(encoding="utf-8"))

    def test_queries_are_independent_and_have_no_invented_history(self):
        rows = sokeplan.draft(self.plan)["searches"]
        self.assertTrue(all(row["status"] == "planned" and "hits" not in row and "date" not in row
                            for row in rows))
        self.assertEqual(len(rows), len(set(row["id"] for row in rows)))
        self.assertEqual(rows[0]["query"], "video lecture playback speed")
        self.assertEqual([row["query"] for row in rows if row["purpose"] == "vocabulary"],
                         ["recorded lecture playback speed", "video lecture time compression"])
        self.assertEqual([r["query"] for r in rows if "site:" in r["query"]],
                         ['"video lecture" "playback speed" site:ucla.edu filetype:pdf after:2020-01-01'])
        self.assertIn("video lecture playback speed poorer recall", [r["query"] for r in rows])
        self.assertEqual(rows[-2]["query"], '"video lecture" "playback speed"')
        self.assertEqual(rows[-1]["query"], '("video lecture"[tiab] OR "recorded lecture"[tiab]) AND '
                         '("playback speed"[tiab] OR "time compression"[tiab])')

    def test_supplied_headings_and_local_terms(self):
        self.plan["concepts"] = [{"terms": ["læring", "læring", "learning"], "mesh": ["Learning"]}]
        self.plan["google"] = {"exclude": ["case study"], "before": "2024-02-29"}
        queries = [r["query"] for r in sokeplan.draft(self.plan)["searches"]]
        self.assertIn('"læring" before:2024-02-29 -"case study"', queries)
        self.assertEqual(queries[-1], '("læring"[tiab] OR "learning"[tiab] OR "Learning"[mh])')
        self.assertEqual(queries.count("læring"), 1)

    def test_reject_bad_dates_and_unsupported_filters(self):
        for filters in ({"site": "https://private.org/path"}, {"site": "a.org other"},
                        {"before": "2023-02-29"}, {"filetype": ".pdf"}, {"exclude": ['"']},
                        {"after": "2025-01-02", "before": "2025-01-01"}, {"unknown": True}):
            with self.subTest(filters=filters), self.assertRaises(ValueError):
                sokeplan.draft({**self.plan, "google": filters})

    def test_optional_pubmed_and_duplicate_keys(self):
        rows = sokeplan.draft({"question": "Q", "concepts": [{"terms": ["læring"]}]})["searches"]
        self.assertNotIn("PubMed", {row["platform"] for row in rows})
        with TemporaryDirectory() as root:
            target = Path(root) / "invalid.json"
            target.write_text('{"question": "x", "question": "y"}', encoding="utf-8")
            proc = subprocess.run([sys.executable, "-S", str(SKILL / "scripts/sokeplan.py"), str(target)],
                                  cwd=root, capture_output=True)
            self.assertEqual(proc.returncode, 2)
            self.assertIn(b"Duplicate JSON", proc.stderr)


if __name__ == "__main__":
    unittest.main()
