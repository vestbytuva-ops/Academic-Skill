"""Check the editable SVG against the same counts used by the text report."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xml.etree import ElementTree as ET

SKILL = Path(__file__).resolve().parents[1] / "skills/academic-skill"
with patch.object(sys, "path", [str(SKILL / "scripts"), *sys.path]):
    import lag_utvalgsfigur as chart
    import sjekk_litteraturutvalg as selection
    import utvalgsflyt as flow


class SelectionDiagram(unittest.TestCase):
    def setUp(self):
        self.log = selection.read_json(SKILL / "assets/litteraturutvalg.json")

    def test_locales_keep_selectable_labels_accessible_descriptions_and_distinct_study_counts(self):
        self.log["records"][5]["reason"] = "Private <note>"
        report = selection.audit(self.log)
        for lang in flow.LANGUAGES:
            raw = chart.diagram(report, lang)
            svg = ET.fromstring(raw)
            self.assertEqual(svg.get("role"), "img")
            self.assertEqual(svg.get("{http://www.w3.org/XML/1998/namespace}lang"), lang)
            desc = svg.find("{*}desc").text
            self.assertEqual(desc, flow.summary(flow.reconcile(report), lang))
            for key, count in report["flow"].items():
                group = svg.find(f".//*[@id='{key}']")
                if key in flow.OPEN:
                    self.assertIsNone(group)
                else:
                    self.assertEqual([x.text for x in group.findall("{*}text")],
                                     [flow.labels(lang)[key], str(count)])
            for value in (b"Private", b"A1", b"kurs1", b"Glossary", b"href=", b"<script"):
                self.assertNotIn(value, raw)

    def test_unfinished_work_is_explicit_and_room_for_wide_totals_grows(self):
        standard = ET.fromstring(chart.diagram(selection.audit(self.log)))
        for ix, stage in ((1, "pending_screen"), (2, "pending_retrieval"), (5, "pending_full_text")):
            self.log["records"][ix]["status"] = stage
        self.log["searches"][0]["hits"] += 123456789
        svg = ET.fromstring(chart.diagram(selection.audit(self.log), "en"))
        self.assertGreater(int(svg.get("width")), int(standard.get("width")))
        self.assertIn("Provisional counts", svg.find("{*}desc").text)
        for key in flow.OPEN:
            group = svg.find(f".//*[@id='{key}']")
            self.assertEqual(group.findall("{*}text")[-1].text, "123456789" if key == "unexported" else "1")

    def test_cli_creates_provisional_output_but_never_replaces_existing_files(self):
        with TemporaryDirectory() as folder:
            log = Path(folder) / "selection.json"
            out = Path(folder) / "figure.svg"
            self.log["searches"][0]["hits"] += 1
            log.write_text(json.dumps(self.log), encoding="utf-8")
            cmd = [sys.executable, "-S", "-X", "utf8", str(SKILL / "scripts/lag_utvalgsfigur.py"),
                   "--language", "en", str(log)]
            run = subprocess.run([*cmd, str(out)], capture_output=True)
            self.assertEqual(run.returncode, 1, run.stderr)
            saved = out.read_bytes()
            self.assertEqual(run.stdout.decode().strip().replace("\r\n", "\n"), ET.fromstring(saved).find("{*}desc").text)
            for target in (out, log, out.with_suffix(".html")):
                result = subprocess.run([*cmd, str(target)], capture_output=True)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(out.read_bytes(), saved)
                self.assertEqual(selection.read_json(log), self.log)
            self.assertEqual(set(Path(folder).iterdir()), {out, log})

    def test_unbalanced_log_never_creates_a_diagram(self):
        with TemporaryDirectory() as folder:
            log = Path(folder) / "selection.json"
            out = Path(folder) / "figure.svg"
            self.log["searches"][0]["hits"] = 0
            log.write_text(json.dumps(self.log), encoding="utf-8")
            cmd = [sys.executable, "-S", str(SKILL / "scripts/lag_utvalgsfigur.py"), str(log), str(out)]
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)
            self.assertFalse(out.exists())

    def test_readme_previews_reproduce_from_the_installed_example(self):
        for name, language in (("utvalg", "nb"), ("selection", "en")):
            expected = SKILL.parents[1] / "assets/readme" / (name + ".svg")
            self.assertEqual(chart.diagram(selection.audit(self.log), language), expected.read_bytes())
