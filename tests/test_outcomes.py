"""Outcome evaluation tests never contact a provider or inspect a signed-in client."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tools import outcomes


class OutcomeCases(unittest.TestCase):
    def test_blind_packet_draws_from_both_existing_collections(self):
        cases = outcomes.cases()
        self.assertEqual({item["source"] for item in cases.values()}, {"evals", "explicit", "selection"})
        packet = outcomes.packet(cases)
        self.assertEqual(len(packet["cases"]), 12)
        self.assertTrue(all(set(item) == {"id", "prompt"} for item in packet["cases"]))
        self.assertEqual(packet["prompt_sha256"], outcomes.digest(packet["cases"]))
        self.assertNotIn("in_evidence", json.dumps(packet))
        packet["cases"][0]["prompt"] += "extra"
        self.assertNotEqual(packet["prompt_sha256"], outcomes.digest(packet["cases"]))

    def test_invalid_ids_dangling_prompts_and_mismatched_attachments_fail_closed(self):
        item = outcomes.read(outcomes.SUITE)[0]
        for rows in ([], [item] * 2, [dict(item, number=0)], [dict(item, number=True)],
                     [dict(item, source="other")], [dict(item, number=65)], [dict(item, criteria={})],
                     [dict(item, id=f"item{i}") for i in range(13)]):
            with self.assertRaises(ValueError):
                outcomes.cases(rows)

    def test_command_runs_offline_from_another_directory_and_preserves_files(self):
        with TemporaryDirectory() as scratch:
            command = [sys.executable, "-S", "-B", str(outcomes.ROOT / "tools/outcomes.py"), "packet.json"]
            subprocess.run(command, cwd=scratch, capture_output=True, check=True)
            packet = Path(scratch) / "packet.json"
            expected = outcomes.packet(outcomes.cases())
            self.assertEqual(outcomes.read(packet), expected)
            self.assertEqual(subprocess.run(command, cwd=scratch, capture_output=True).returncode, 2)
            self.assertEqual(outcomes.read(packet), expected)
