"""Exercise the optional search history through the existing evidence ledger."""

import json
from pathlib import Path
import subprocess
import sys
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills" / "academic-skill"
sys.path.insert(0, str(SKILL / "scripts"))
from sjekk_forskningslogg import report


class SearchTrail(unittest.TestCase):
    def setUp(self):
        self.example = SKILL / "assets/research/web-ledger.json"
        self.log = json.loads(self.example.read_text(encoding="utf-8"))

    def test_two_reports_are_one_experiment_and_one_plan_is_not_a_search(self):
        result = report(self.log)
        trace = result["search_trace"]
        self.assertEqual(trace["status"], {"run": ["web1", "web2"], "planned": ["db1"], "blocked": []})
        self.assertEqual(trace["claims"][0]["reported_support_by_origin"], {"Murphy-E1": ["M", "U"]})
        self.assertEqual(trace["claims"][1]["reported_support_by_origin"], {})
        self.assertTrue(any("share origin" in note for note in result["review"]))
        self.assertNotIn("lecture video", json.dumps(result))
        self.assertNotIn("https://", json.dumps(result))

    def test_preserve_legacy_format_and_avoid_false_independence(self):
        self.log.pop("searches")
        self.assertNotIn("search_trace", report(self.log))
        self.log["searches"] = []
        self.log["sources"][0]["origins"] = []
        review = " ".join(report(self.log)["review"])
        for message in ("unknown origin", "No executed", "no discovery"):
            self.assertIn(message, review)

    def test_blocked_is_not_zero_and_chasing_needs_a_seed(self):
        last = self.log["searches"][-1]
        last.update(status="blocked", reason="No access", date="2026-12-29")
        self.assertEqual(report(self.log)["search_trace"]["status"]["blocked"], ["db1"])
        last["hits"] = 0
        with self.assertRaises(ValueError):
            report(self.log)
        last.pop("hits")
        last.pop("reason")
        last.update(status="run", purpose="forward", scope="Reviewed first page", filters="none", found=[])
        with self.assertRaises(ValueError):
            report(self.log)
        last.update(seed="M", screened=0, hits=0)
        self.assertEqual(report(self.log)["search_trace"]["status"]["run"][-1], "db1")
        self.log["searches"].insert(0, self.log["searches"].pop())
        with self.assertRaises(ValueError):
            report(self.log)
        self.log["sources"][0]["supplied"] = True
        report(self.log)

    def test_early_plan_has_no_sources_or_results(self):
        trace = report({"question": "Q", "searches": self.log["searches"][-1:]})
        self.assertEqual(trace["search_trace"]["status"]["run"], [])
        self.assertIn("No executed searches recorded", trace["review"])

    def test_reject_bad_dates_ids_counts_and_planned_hits(self):
        for change in ({"date": "2024-02-30"}, {"found": ["no-id"]}, {"found": ["M", "M"]},
                       {"hits": True}, {"screened": 1}, {"screened": 5, "hits": 4},
                       {"id": "db1"}, {"status": "planned"}, {"status": "oops"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                log = {**self.log, "searches": [{**self.log["searches"][0], **change}, *self.log["searches"][1:]]}
                report(log)

    def test_referral_parameters_cannot_hide_shared_locator(self):
        self.log["sources"][1]["locator"] = self.log["sources"][0]["locator"].replace(
            "#page=4", "?utm_source=chatgpt.com#page=3")
        notes = " ".join(report(self.log)["review"])
        self.assertIn("same URL", notes)
        self.assertIn("referral", notes)
        self.log["sources"][1]["locator"] = "https://user:pass@example.org/"
        with self.assertRaises(ValueError):
            report(self.log)

    def test_cli_returns_review_without_echoing_queries(self):
        proc = subprocess.run([sys.executable, "-S", str(SKILL / "scripts/sjekk_forskningslogg.py"),
                               str(self.example), "--json"], capture_output=True)
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(json.loads(proc.stdout)["search_trace"]["found_by"]["M"], ["web1"])


if __name__ == "__main__":
    unittest.main()
