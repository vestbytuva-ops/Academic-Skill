"""Exercise private records through the installed command line and real local files."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/academic-skill/scripts/learning_profile.py"
VOICE = {"action": "put", "id": "opening",
         "entry": {"kind": "voice", "basis": "stated", "language": "nb", "genre": "rapport",
                   "subject": "*", "note": "Åpne med observasjonen."}}


class PrivateRecord(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.folder = Path(area.name).resolve()
        self.path = self.folder / "learner.json"

    def cli(self, command, *args, data=None, error=False, file=None):
        raw = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False).encode("utf-8")
        result = subprocess.run([sys.executable, "-B", "-S", str(SCRIPT), command, str(file or self.path), *args],
                                input=raw, capture_output=True, timeout=15, cwd=self.folder)
        self.assertEqual(result.returncode, 2 if error else 0, result.stderr)
        if error:
            self.assertFalse(result.stdout)
            self.assertNotIn(b"learner.json", result.stderr)
            self.assertNotIn(b"private draft", result.stderr)
            return None
        return json.loads(result.stdout)

    def save(self, change):
        plan = self.cli("preview", data=change)
        return self.cli("apply", "--approval", plan["approval"], data=change)

    def selected(self, lang="nb", genre="rapport", subject="geografi"):
        return self.cli("select", "--language", lang, "--genre", genre, "--subject", subject)

    def test_exact_scope_preview_and_lifecycle(self):
        self.assertEqual(self.selected()["status"], "inactive")
        self.assertEqual(self.cli("preview", data=VOICE)["after"], VOICE["entry"])
        self.assertEqual(list(self.folder.iterdir()), [])
        self.assertEqual(self.save(VOICE)["revision"], 1)
        self.assertEqual(self.selected(subject="matematikk")["entries"]["opening"], VOICE["entry"])
        self.assertFalse(self.selected("nn")["entries"])
        self.assertFalse(self.selected(genre="essay")["entries"])
        self.save({"action": "disable"})
        self.assertEqual(self.selected(), {"status": "inactive", "entries": {}})
        self.assertIn("opening", self.cli("show")["entries"])
        self.save({"action": "enable"})
        self.assertIn("opening", self.selected()["entries"])
        self.save({"action": "remove", "id": "opening"})
        self.assertNotIn(b"observasjonen", self.path.read_bytes())
        self.save({"action": "delete"})
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_tampered_stale_and_different_destination(self):
        other = self.folder / "another.json"
        first = self.cli("preview", data=VOICE)
        self.cli("apply", "--approval", first["approval"], data=VOICE, file=other, error=True)
        self.assertFalse(other.exists())
        changed = {**VOICE, "entry": {**VOICE["entry"], "note": "Endret tekst."}}
        self.cli("apply", "--approval", first["approval"], data=changed, error=True)
        self.save(VOICE)
        removal = {"action": "delete"}
        old = self.cli("preview", data=removal)
        self.save(changed)
        self.cli("apply", "--approval", old["approval"], data=removal, error=True)
        self.assertEqual(self.selected()["entries"]["opening"], changed["entry"])
        self.assertNotIn(b"observasjonen", self.path.read_bytes())

    def test_advice_and_dated_progress_stay_separate(self):
        base = {"subject": "norsk", "language": "nn", "genre": "analyse", "note": "Tolk ordvalet."}
        self.save({"action": "put", "id": "advice", "entry": {**base, "kind": "feedback", "basis": "teacher"}})
        task = {"kind": "practice", **base, "date": "2026-02-10", "goal": "Ordval",
                "outcome": "helped", "next": "Prøv eit nytt døme."}
        self.save({"action": "put", "id": "attempt", "entry": task})
        self.assertEqual(set(self.selected("NN", "Analyse", "Norsk")["entries"]), {"attempt", "advice"})
        self.assertFalse(self.selected()["entries"])
        self.cli("preview", data={"action": "put", "id": "bad", "entry": {**task, "date": "2026-02-30"}},
                 error=True)

    def test_invalid_inputs_and_private_content_do_not_leak(self):
        for bad in [b'{"action": "private draft", "action":"put"}', b"private draft",
                    {**VOICE, "draft": "private draft"},
                    {**VOICE, "entry": {**VOICE["entry"], "grade": 6}}, {"action": "delete"}]:
            self.cli("preview", data=bad, error=True)
        self.cli("preview", data=VOICE, file="relative.json", error=True)
        self.path.write_text('{"unrelated":"private draft"}', encoding="utf-8")
        self.cli("preview", data=VOICE, error=True)
        self.assertIn(b"private draft", self.path.read_bytes())

    def test_lock_and_repository_protection(self):
        token = self.cli("preview", data=VOICE)["approval"]
        lock = self.path.with_suffix(".json.lock")
        lock.touch()
        self.cli("apply", "--approval", token, data=VOICE, error=True)
        self.assertTrue(lock.is_file())
        self.assertFalse(self.path.exists())
        (self.folder / ".git").mkdir()
        self.cli("preview", data=VOICE, error=True)
