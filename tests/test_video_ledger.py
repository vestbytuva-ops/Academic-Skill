"""Check timed evidence and mixed source types through the research workflow."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills" / "academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import sjekk_forskningslogg as ledger


class VideoLedger(unittest.TestCase):
    def setUp(self):
        self.root = SKILL / "assets/research"
        self.file = self.root / "video-ledger.json"
        self.log = ledger.read_json(self.file)
        self.source = self.log["sources"][0]
        self.evidence = self.log["claims"][0]["evidence"][0]
        self.bindings = [("V1", self.root / "seminar.vtt")]

    def report(self):
        return ledger.report(self.log, bindings=self.bindings)

    def test_manual_track_and_printed_scope(self):
        result = self.report()
        self.assertEqual(result["review"], [])
        self.assertEqual(result["coverage"]["V1"]["checked"], "caption_text_only")
        self.assertEqual(result["matches"][1]["ranges"][0]["first_cue"], 3)
        self.assertEqual(result["matches"][1]["other_occurrences"], 1)
        self.assertEqual(result["quantities"][0]["checked"], 1)
        output = subprocess.check_output([sys.executable, "-S", str(SKILL / "scripts/sjekk_forskningslogg.py"),
                                          str(self.file), "--source", "V1", str(self.bindings[0][1])])
        self.assertIn(b"caption text only", output)
        self.assertIn(b"00:00:04.000", output)
        self.assertNotIn(b"fjorten", output)

    def test_wrong_time_excludes_quote_from_numeric_checks(self):
        self.evidence.update(start="00:00:01.000", end="00:00:03.300")
        result = self.report()
        self.assertEqual(result["matches"][0]["status"], "wrong_time")
        self.assertEqual(result["matches"][0]["other_ranges"][0]["start"], "00:00:04.000")
        self.assertNotIn("svar", [entry["claim"] for entry in result["quantities"]])
        self.assertIn("wrong_time", result["review"][0])

    def test_track_class_and_missing_time_require_review(self):
        for track in ("automatic", "translation", "unknown"):
            self.source["track"] = track
            self.assertIn(track, " ".join(self.report()["review"]))
        self.source.pop("track")
        self.source.pop("track_language")
        self.evidence.pop("start")
        self.evidence.pop("end")
        flags = " ".join(self.report()["review"])
        self.assertIn("unknown", flags)
        self.assertIn("interval", flags)
        self.assertIn("language", flags)

    def test_no_implicit_open_and_no_status_from_a_different_format(self):
        self.source["locator"] = "https://example.org/untouched/"
        with patch.object(Path, "read_text", side_effect=AssertionError("implicit read")):
            result = ledger.report(self.log)
        self.assertEqual(result["scope"], "recorded_quotes")
        self.assertIn("not checked", " ".join(result["review"]))
        self.bindings = [("V1", SKILL / "assets/ordliste-A1.txt")]
        with self.assertRaisesRegex(ValueError, "caption"):
            self.report()

    def test_bad_windows_and_mislabelled_pages(self):
        for changes in ({"page": 4}, {"start": "00:00:08.000"}, {"start": None}, {"end": "1:2"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                log = ledger.read_json(self.file)
                log["claims"][0]["evidence"][0].update(changes)
                ledger.report(log, bindings=self.bindings)
        self.evidence.pop("end")
        with self.assertRaises(ValueError):
            self.report()

    def test_mixed_srt_text_and_vtt_without_releasing_source_contents(self):
        with TemporaryDirectory() as root:
            text = Path(root) / "local.txt"
            text.write_text("A local excerpt.", encoding="utf-8")
            self.log["sources"] += [
                {"id": "T", "title": "Excerpt", "locator": "local", "access": "excerpt"},
                {"id": "EN", "title": "English captions", "locator": "local", "access": "excerpt",
                 "track": "translation", "track_language": "en"}]
            self.log["claims"].append({"id": "extra", "text": "A local excerpt.", "evidence": [
                {"source": "T", "location": "line 1", "assessment": "supports", "quote": "A local excerpt."},
                {"source": "EN", "location": "subtitle", "assessment": "limits", "quote": "We did not measure grades.",
                 "start": "00:00:15,000", "end": "00:00:17,000"}]})
            self.bindings.extend([("T", text), ("EN", self.root / "seminar.srt")])
            result = self.report()
            self.assertEqual(result["coverage"]["T"], {"pages": 1, "unreadable_pages": []})
            self.assertEqual(result["coverage"]["EN"]["format"], "srt")
            self.assertEqual([m["status"] for m in result["matches"]], ["exact"] * 4)
            self.assertNotIn("We did not", json.dumps(result))
            self.assertIn("translation", " ".join(result["review"]))


if __name__ == "__main__":
    unittest.main()
