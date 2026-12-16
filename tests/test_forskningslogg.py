"""Exercise the research ledger with traceable and unresolved claims."""

from unittest.mock import patch
import sys
from tempfile import TemporaryDirectory
import json
from pathlib import Path
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import sjekk_forskningslogg as ledger


class ResearchLedger(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((SKILL / "assets/forskningslogg.json").read_text(encoding="utf-8"))

    def test_json_reader_preserves_bom_input_and_rejects_ambiguous_evidence(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / "log.json"
            source.write_text(json.dumps(self.data), encoding="utf-8-sig")
            self.assertEqual(ledger.read_json(source), self.data)
            for raw, message in (
                ('{"claims":[{"assessment":"limits","assessment":"supports"}]}', "Duplicate JSON field"),
                ('{"sample": NaN}', "Invalid JSON number"),
            ):
                with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, message):
                    source.write_text(raw, encoding="utf-8")
                    ledger.read_json(source)

    def test_example_has_recorded_support(self):
        self.assertEqual(ledger.audit(self.data), (1, 1, []))

    def test_abstract_alone_leaves_claim_open(self):
        self.data["sources"][0]["access"] = "abstract"
        _, _, items = ledger.audit(self.data)
        self.assertTrue(any("abstract" in item for item in items))
        self.assertTrue(any("no recorded support" in item for item in items))

    def test_counterevidence_is_flagged_even_with_support(self):
        self.data["claims"][0]["evidence"].append(
            {"source": "mandag", "location": "Table 2", "assessment": "contradicts"}
        )
        _, _, items = ledger.audit(self.data)
        self.assertEqual(items, ["c1: mandag (contradicts, excerpt)"])

    def test_unknown_source_and_missing_text_location_are_errors(self):
        evidence = self.data["claims"][0]["evidence"][0]
        evidence["source"] = "unknown"
        with self.assertRaisesRegex(ValueError, "unknown source"):
            ledger.audit(self.data)
        evidence["source"] = "mandag"
        del evidence["location"]
        with self.assertRaisesRegex(ValueError, "location"):
            ledger.audit(self.data)
