"""Verify source discovery, reference routing and all installable archives."""
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree
from zipfile import ZipFile, is_zipfile

import jsonschema
import yaml

from tools import verify_codex

ROOT = Path(__file__).resolve().parents[1]
NAME = "academic-skill"
MAIN = ROOT / "skills" / NAME
SKILL_ZIP = "academic-skill.zip"
CHATGPT_ZIP = "academic-skill-chatgpt-plugin.zip"
CLAUDE_ZIP = "academic-skill-claude-plugin.zip"
MANIFEST = ".claude-plugin/plugin.json"
ARCHIVES = {".zip", ".skill"}
LINK = re.compile(r"\[[^\]]*\]\((<[^>]+>|[^ )]+)\)")


def document(path):
    return json.loads(path.read_text(encoding="utf-8"))


def inventory(directory):
    return {p.relative_to(directory).as_posix(): p for p in directory.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"}


def run_build(root, *args, check=True):
    return subprocess.run([sys.executable, "-B", "-X", "utf8", str(root / "tools/build.py"), *args],
                          cwd=root, check=check, capture_output=True, encoding="utf-8")


class AcademicPackages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        area = tempfile.TemporaryDirectory()
        cls.addClassCleanup(area.cleanup)
        cls.built = Path(area.name) / "package"
        cls.built.mkdir()
        for directory in ("skills", "tools", "assets", "labs"):
            shutil.copytree(ROOT / directory, cls.built / directory,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        shutil.copy2(ROOT / "plugin.json", cls.built / "plugin.json")
        run_build(cls.built)

    def test_exact_skill_registry_and_metadata(self):
        catalog = document(ROOT / "tools/catalog.json")
        self.assertEqual(set(catalog), {NAME})
        self.assertEqual({p.name for p in (ROOT / "skills").iterdir() if p.is_dir()}, {NAME})
        self.assertEqual(list((ROOT / "skills").rglob("SKILL.md")), [MAIN / "SKILL.md"])
        raw = (MAIN / "SKILL.md").read_bytes()
        self.assertTrue(raw.startswith(b"---\n"))
        self.assertNotIn(b"\r", raw)
        _, header, body = raw.decode().split("---\n", 2)
        meta = yaml.safe_load(header)
        self.assertEqual(meta["name"], NAME)
        self.assertTrue(0 < len(meta["description"]) <= 200)
        self.assertLess(len(body.splitlines()), 300)
        ui = yaml.safe_load((MAIN / "agents/openai.yaml").read_text(encoding="utf-8"))
        self.assertTrue(ui["policy"]["allow_implicit_invocation"])
        self.assertEqual(ui["interface"]["display_name"], catalog[NAME]["display_name"])
        self.assertEqual(ui["interface"]["default_prompt"], f"Use ${NAME}. {catalog[NAME]['prompt_en']}")
        self.assertTrue(25 <= len(ui["interface"]["short_description"]) <= 64)

    def test_verifier_checks_name_label_and_scope(self):
        catalog = document(ROOT / "tools/catalog.json")
        row = {"name": NAME, "scope": "user", "enabled": True,
               "interface": {"displayName": catalog[NAME]["display_name"]}}
        verify_codex.verify_labels([row, {**row, "name": "unrelated"}], catalog, "user")
        retired = {**row, "name": "humanizer", "interface": {"displayName": "Academic Copyediting"}}
        verify_codex.verify_labels([row, {**retired, "scope": "repo"}], catalog, "user")
        for extra in (row, retired):
            with self.subTest(extra=extra["name"]), self.assertRaises(RuntimeError):
                verify_codex.verify_labels([row, extra], catalog, "user")
        for changed in ({"name": "unrelated"}, {"enabled": False}, {"scope": "repo"},
                        {"interface": {"displayName": "Previous display name"}}):
            with self.subTest(changed=changed), self.assertRaises(RuntimeError):
                verify_codex.verify_labels([{**row, **changed}], catalog, "user")

    def test_markdown_links_and_routing(self):
        links = {}
        for doc in [*MAIN.rglob("*.md"), *ROOT.glob("*.md"), *(ROOT / "docs").glob("*.md")]:
            targets = set()
            for link in LINK.findall(doc.read_text(encoding="utf-8")):
                url = urlsplit(link.strip("<>"))
                if url.scheme or not url.path:
                    continue
                with self.subTest(page=doc.name, link=link):
                    target = (doc.parent / unquote(url.path)).resolve()
                    if doc.is_relative_to(MAIN):
                        self.assertTrue(target.is_relative_to(MAIN) and target.is_file(), target)
                    else:
                        self.assertTrue(target.is_relative_to(ROOT) and target.exists(), target)
                    targets.add(target)
            links[doc] = targets

        reached = {MAIN / "SKILL.md"}
        pending = list(reached)
        while pending:
            unseen = links.get(pending.pop(), set()) - reached
            reached.update(unseen)
            pending.extend(unseen)
        references = set((MAIN / "references").rglob("*.md"))
        self.assertTrue(references.issubset(reached), references - reached)

    def test_shared_guides_are_english_first_in_every_upload(self):
        guides = {
            "forskningsarbeid.md": ("# Research from question to revision", "scripts/sjekk_forskningslogg.py"),
            "fagfellesvar.md": ("# Respond to reviewers and advisers", "R1.2b"),
            "doi-kontroll.md": ("# Check DOIs, bibliographic fields and publication status", "scripts/sjekk_doi.py"),
            "referanseliste.md": ("# Audit references and citations", "scripts/sjekk_referanser.py"),
            "innleveringskontroll.md": ("# Check a submission locally", "--text en"),
            "latex-manuskript.md": ("# LaTeX manuscripts and local compilation", "scripts/bygg_latex.py"),
            "office-filer.md": ("# Work with Office files", "datarapporter.md"),
            "pdf-og-utskrift.md": ("# PDFs and print layout", "assets/utskrift.css"),
            "presentasjoner.md": ("# Plan a presentation", "four minutes"),
            "pikselkunst.md": ("# From reference image to pixel sprite", "scripts/pixel_art.py"),
            "uml-notasjon.md": ("# Choose and use UML diagrams", "scripts/make_class_diagram.py"),
            "powerpoint-design.md": ("# PowerPoint design and animation", "scripts/animate_powerpoint.py"),
        }
        legacy_anchors = {
            "uml-notasjon.md": ("les-et-klassediagram", "generer-og-kontroller-diagrammet"),
            "powerpoint-design.md": ("velg-et-visuelt-uttrykk", "lag-en-redigerbar-powerpoint-fil"),
            "forskningsarbeid.md": ("forskningsarbeid-fra-spørsmål-til-revisjon",),
            "referanseliste.md": ("referanseliste-og-henvisninger",),
            "innleveringskontroll.md": ("kontroller-en-innlevering-lokalt",),
        }
        for archive, prefix in ((SKILL_ZIP, NAME), (CHATGPT_ZIP, "skills/" + NAME),
                                (CLAUDE_ZIP, "skills/" + NAME)):
            with self.subTest(archive=archive), ZipFile(self.built / "dist" / archive) as package:
                entry = package.read(prefix + "/SKILL.md").decode("utf-8")
                for name, (heading, example) in guides.items():
                    with self.subTest(guide=name):
                        self.assertIn("references/" + name, entry)
                        content = package.read(prefix + "/references/" + name).decode("utf-8")
                        self.assertTrue(content.startswith(heading + "\n"))
                        self.assertIn(example, content)
                        for anchor in legacy_anchors.get(name, ()):
                            self.assertIn(f'<a id="{anchor}"></a>', content)
                source = package.read(prefix + "/assets/doi/kilder.json").decode("utf-8")
                self.assertIn("Writing in pairs", source)

    def test_source_tree_and_git_index_are_archive_free(self):
        stray = []
        for directory, subdirs, files in os.walk(ROOT):
            if Path(directory) == ROOT:
                subdirs[:] = [d for d in subdirs if d not in {".git", "dist"}]
            stray.extend(str(Path(directory, f).relative_to(ROOT))
                         for f in files if Path(f).suffix.lower() in ARCHIVES)
        self.assertEqual(stray, [])
        if (ROOT / ".git").exists() and shutil.which("git"):
            cmd = ["git", "-C", str(ROOT), "ls-files", "-z"]
            tracked = subprocess.check_output(cmd).split(b"\0")
            self.assertFalse(any(p.lower().endswith((b".zip", b".skill")) for p in tracked),
                             "An archive is tracked; git archive would include it.")

    def test_manifests_marketplaces_and_icon(self):
        manifest = document(ROOT / "plugin.json")
        schema = document(ROOT / "tests/schemas/plugin-1.0.0.json")
        self.assertEqual(manifest["$schema"], schema["$id"])
        jsonschema.Draft202012Validator.check_schema(schema)
        jsonschema.Draft202012Validator(schema).validate(manifest)
        ui = manifest["extensions"]["com.openai"]["interface"]
        self.assertEqual(ui["displayName"], "Academic Skill")
        self.assertLessEqual(len(ui["shortDescription"]), 30)
        self.assertLessEqual(len(ui["longDescription"]), 4000)
        for field in ("logo", "composerIcon"):
            data = (ROOT / ui[field]).read_bytes()
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
            width, height = struct.unpack(">II", data[16:24])
            self.assertEqual(width, height)
            self.assertGreaterEqual(width, 48)
        codex = document(ROOT / ".codex-plugin/plugin.json")
        self.assertEqual(codex["interface"], ui)
        self.assertEqual((ROOT / codex["skills"]).resolve(), ROOT / "skills")
        self.assertEqual((MAIN / "VERSION").read_text(encoding="ascii"), manifest["version"] + "\n")
        for path in (MANIFEST, ".codex-plugin/plugin.json"):
            adapter = document(ROOT / path)
            self.assertEqual((adapter["name"], adapter["version"]), (NAME, manifest["version"]))
        for path in (".agents/plugins/marketplace.json", ".claude-plugin/marketplace.json"):
            market = document(ROOT / path)
            self.assertEqual(market["name"], "academic-tools")
            plugin, = market["plugins"]
            self.assertEqual(plugin["name"], NAME)
            source = plugin["source"]
            self.assertEqual((ROOT / (source["path"] if isinstance(source, dict) else source)).resolve(), ROOT)
        for path in (MANIFEST, ".claude-plugin/marketplace.json", ".codex-plugin/plugin.json",
                     ".agents/plugins/marketplace.json", "skills/academic-skill/agents/openai.yaml"):
            self.assertEqual((self.built / path).read_bytes(), (ROOT / path).read_bytes(), path)

    def test_all_archives_have_the_exact_upload_layout(self):
        dist = self.built / "dist"
        self.assertEqual(set(inventory(dist)), {SKILL_ZIP, CLAUDE_ZIP, CHATGPT_ZIP})
        files = inventory(MAIN)
        self.assertIn("SKILL.md", files)
        for archive in (SKILL_ZIP, CLAUDE_ZIP, CHATGPT_ZIP):
            prefix = NAME + "/" if archive == SKILL_ZIP else "skills/" + NAME + "/"
            expected = {prefix + path: source for path, source in files.items()}
            if archive == CLAUDE_ZIP:
                expected[MANIFEST] = ROOT / MANIFEST
            elif archive == CHATGPT_ZIP:
                expected["plugin.json"] = ROOT / "plugin.json"
                expected["assets/icon.png"] = ROOT / "assets/icon.png"
            with self.subTest(archive=archive), ZipFile(dist / archive) as package:
                self.assertIsNone(package.testzip())
                self.assertCountEqual(package.namelist(), expected)
                for path, original in expected.items():
                    content = package.read(path)
                    self.assertNotIn(Path(path).suffix.lower(), ARCHIVES, path)
                    self.assertFalse(is_zipfile(io.BytesIO(content)), path)
                    self.assertEqual(content, original.read_bytes(), path)

    def test_bundled_material_notices_in_every_archive(self):
        notices = (
            "references/third-party-notices.md",
            "assets/csl/ATTRIBUTION.md",
            "references/spillutvikling/LICENSE.txt",
            "references/spillutvikling/NOTICE.txt",
        )
        styles = tuple(p.relative_to(MAIN).as_posix() for p in (MAIN / "assets/csl").glob("*.csl"))
        self.assertEqual(len(styles), 4)
        for archive in (SKILL_ZIP, CHATGPT_ZIP, CLAUDE_ZIP):
            prefix = NAME + "/" if archive == SKILL_ZIP else "skills/" + NAME + "/"
            with self.subTest(archive=archive), ZipFile(self.built / "dist" / archive) as package:
                for path in (*notices, *styles):
                    with self.subTest(path=path):
                        self.assertEqual(package.read(prefix + path), (MAIN / path).read_bytes())
                self.assertIn(b"no declared project-wide license", package.read(prefix + notices[0]))
        self.assertNotIn("LICENSE", {p.name for p in ROOT.iterdir() if p.is_file()})

    def test_new_workflows_from_both_installs_without_network_or_credentials(self):
        version = document(ROOT / "plugin.json")["version"]
        newer = f"{int(version.split('.')[0]) + 1}.0.0"
        env = {k: v for k, v in os.environ.items() if k not in {"DEVIN_ORG_ID", "DEVIN_API_KEY"}}
        env["ACADEMIC_SKILL_NO_UPDATE_CHECK"] = "1"
        for archive, prefix in ((SKILL_ZIP, NAME), (CLAUDE_ZIP, "skills/" + NAME)):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with ZipFile(self.built / "dist" / archive) as package:
                    package.extractall(root)
                skill = root / prefix

                def run(script, *args):
                    # Invoke from outside the skill without site packages or a checkout on sys.path.
                    output = subprocess.check_output(
                        [sys.executable, "-E", "-B", "-S", str(skill / "scripts" / script), *args],
                        cwd=root, env=env,
                    )
                    return json.loads(output)

                self.assertEqual(run("curriculum.py", "--system", "Canada")["status"], "clarify")
                norway = run("curriculum.py", "--system", "Noreg")
                self.assertEqual(urlsplit(norway["url"]).hostname, "www.udir.no")
                programme = run("curriculum.py", "--system", "Norway", "--programme", "IB")
                self.assertEqual(urlsplit(programme["url"]).hostname, "www.ibo.org")

                result = run("curriculum.py", "--system", "Norway", "--subject", "norsk", "--stage", "vg3-pb",
                             "--date", "2026-10-12")
                self.assertEqual((result["code"], result["stage"]), ("NOR01-08", "vg3-pb"))
                self.assertTrue(result["url"].endswith("/kv1115"))
                sample = run("voice_review.py", skill / "assets/voice-example.json")
                self.assertEqual(sample["samples_using_opening"], [2, 1])
                self.assertFalse(sample["protected_changes"])
                self.assertEqual(run("search_lab.py", "trace", "4", "2", "4", "4", "4", "9")["index"], 1)
                task = run("practice.py", skill / "assets/research/practice.json", "--next",
                           skill / "assets/research/attempts.json", "--as-of", "2026-09-15")
                self.assertEqual(task["item"], "A1")
                self.assertNotIn("answer", task)
                file = root.resolve() / "unsaved.json"
                self.assertEqual(run("learning_profile.py", "progress", file, "--genre", "rapport",
                                     "--language", "nb", "--subject", "norsk")["status"], "inactive")
                self.assertFalse(file.exists())

                self.assertEqual(run("check_updates.py")["status"], "disabled")
                release = root / "release.json"
                release.write_text(json.dumps({"tag_name": "v" + newer, "prerelease": False,
                                               "draft": False}), encoding="utf-8")
                result = run("check_updates.py", "--release-file", release)
                self.assertEqual((result["installed"], result["latest"], result["status"]),
                                 (version, newer, "outdated"))

                preview = run("devin.py", "preview", skill / "assets/devin.json", "--max-acu", "2")
                self.assertFalse(preview["sent"])
                self.assertIsNone(preview["organization"])
                self.assertEqual(preview["body"]["max_acu_limit"], 2)
                self.assertNotIn("review_code", preview)

    def test_visual_tools_work_from_both_upload_archives(self):
        for archive, prefix in ((SKILL_ZIP, NAME), (CLAUDE_ZIP, "skills/" + NAME)):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                location = Path(directory)
                with ZipFile(self.built / "dist" / archive) as package:
                    package.extractall(location)
                skill = location / prefix
                output = location / "result.drawio"
                subprocess.run(
                    [sys.executable, "-B", str(skill / "scripts/make_drawio.py"),
                     str(skill / "assets/kildearbeid.json"), str(output)],
                    check=True, capture_output=True,
                )
                graph = ElementTree.parse(output)
                self.assertTrue(graph.findall(".//mxCell[@vertex='1']"))
                self.assertTrue(graph.findall(".//mxCell[@edge='1']"))
                for resource in ("scripts/pixel_art.py", "scripts/render_plantuml.py",
                                 "assets/utkast-tilstand.mmd"):
                    self.assertTrue((skill / resource).is_file(), resource)

    def test_class_diagram_formats_from_both_upload_archives(self):
        for archive, prefix in ((SKILL_ZIP, NAME), (CLAUDE_ZIP, "skills/" + NAME)):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                location = Path(directory)
                with ZipFile(self.built / "dist" / archive) as package:
                    package.extractall(location)
                skill = location / prefix
                command = [sys.executable, "-B", str(skill / "scripts/make_class_diagram.py"),
                           str(skill / "assets/klassediagram.json")]
                for suffix in ("puml", "mmd", "drawio"):
                    subprocess.run(command + [str(location / f"kurs.{suffix}")], check=True, capture_output=True)

                plantuml = (location / "kurs.puml").read_text(encoding="utf-8")
                mermaid = (location / "kurs.mmd").read_text(encoding="utf-8")
                self.assertIn('abstract class "Kursressurs" as UML_C2', plantuml)
                self.assertIn('class UML_C2["Kursressurs"] {\n  <<abstract>>', mermaid)
                self.assertIn("+endreTittel(nyTittel: String): void", plantuml)
                self.assertIn("+endreTittel(nyTittel: String) void", mermaid)
                self.assertIn("UML_C5 --|> UML_C2", plantuml)
                self.assertIn("UML_C2 <|-- UML_C5", mermaid)
                for relation in ('UML_C3 "0..1" -- "0..*" UML_C2',
                                 'UML_C1 "0..*" o-- "1..*" UML_C2', 'UML_C1 "1" *-- "1..*" UML_C4'):
                    self.assertIn(relation, plantuml)
                    self.assertIn(relation, mermaid)

                graph = ElementTree.parse(location / "kurs.drawio")
                cells = {cell.get("id"): cell for cell in graph.findall(".//mxCell")}
                self.assertIn("fontStyle=3", cells["UML_C2"].get("style"))
                inherit = cells["relation-1"]
                self.assertEqual((inherit.get("source"), inherit.get("target")), ("UML_C5", "UML_C2"))
                self.assertIn("endArrow=block;endFill=0", inherit.get("style"))
                self.assertIn("startArrow=none;endArrow=none", cells["relation-3"].get("style"))
                self.assertIn("startArrow=diamond;startFill=0", cells["relation-4"].get("style"))
                self.assertIn("startArrow=diamond;startFill=1", cells["relation-5"].get("style"))
                self.assertEqual(cells["relation-3-from"].get("value"), "0..1")
                self.assertEqual(cells["relation-3-to"].get("value"), "0..*")
                self.assertLess(float(cells["relation-3-from"].find("mxGeometry").get("x")), 0)
                self.assertGreater(float(cells["relation-3-to"].find("mxGeometry").get("x")), 0)

    def test_class_diagram_english_diagnostics_in_every_upload(self):
        for archive, prefix in ((SKILL_ZIP, NAME), (CHATGPT_ZIP, "skills/" + NAME),
                                (CLAUDE_ZIP, "skills/" + NAME)):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with ZipFile(self.built / "dist" / archive) as package:
                    package.extractall(root)
                script = root / prefix / "scripts/make_class_diagram.py"
                model = root / prefix / "assets/klassediagram.json"
                help_result = subprocess.run([sys.executable, str(script), "--help"],
                                             capture_output=True, text=True)
                self.assertEqual(help_result.returncode, 0)
                self.assertIn("Omit to validate the model", help_result.stdout)
                valid = subprocess.run([sys.executable, str(script), str(model)],
                                       capture_output=True, text=True)
                self.assertEqual(valid.returncode, 0, valid.stderr)
                self.assertRegex(valid.stdout, r"PASS: \d+ classes and \d+ relations")
                invalid = subprocess.run([sys.executable, str(script), str(model), "invalid.svg"],
                                         capture_output=True, text=True)
                self.assertEqual(invalid.returncode, 2)
                self.assertIn("Output must have a .puml, .mmd or .drawio extension", invalid.stderr)

    def test_visual_tool_diagnostics_in_every_upload(self):
        cases = (
            ("make_drawio.py", ("unused.json", "invalid.svg"), "Output must have a .drawio extension"),
            ("render_plantuml.py", ("unused.puml", "invalid.txt", "--jar", "unused.jar"),
             "Output must have a .svg or .png extension"),
            ("pixel_art.py", ("sprite", "unused.png", "invalid.gif", "--width", "32", "--height", "32"),
             "Output must have a .png extension"),
        )
        for archive, prefix in ((SKILL_ZIP, NAME), (CHATGPT_ZIP, "skills/" + NAME),
                                (CLAUDE_ZIP, "skills/" + NAME)):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with ZipFile(self.built / "dist" / archive) as package:
                    package.extractall(root)
                for script, args, expected in cases:
                    with self.subTest(script=script):
                        result = subprocess.run([sys.executable, str(root / prefix / "scripts" / script), *args],
                                                cwd=root, capture_output=True, text=True)
                        self.assertEqual(result.returncode, 2, result.stderr)
                        self.assertIn(expected, result.stderr)
                sprite = subprocess.run([sys.executable, str(root / prefix / "scripts/pixel_art.py"), "--help"],
                                        capture_output=True, text=True)
                self.assertEqual(sprite.returncode, 0, sprite.stderr)
                self.assertIn("Create one PNG sprite", sprite.stdout)

    def test_class_diagram_rejects_invalid_models_before_export(self):
        command = [sys.executable, "-B", str(MAIN / "scripts/make_class_diagram.py")]
        classes = [{"name": "A"}, {"name": "B"}]
        edge = {"kind": "inheritance", "from": "A", "to": "B"}
        cases = [
            ([dict(edge, to="Ukjent")], "defined classes"),
            ([dict(edge, to_count="1")], "inheritance has no multiplicity"),
            ([edge, dict(edge, **{"from": "B", "to": "A"})], "cycle"),
            ([dict(edge, kind="association", to_count="5..2")], "lower bound"),
            ([dict(edge, kind="composition", from_count="1..*")], "cannot exceed 1"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "model.json"
            output = Path(directory) / "diagram.drawio"
            source.write_text(json.dumps({"classes": classes}), encoding="utf-8")
            subprocess.run(command + [str(source)], check=True, capture_output=True)
            for relations, error in cases:
                with self.subTest(error=error):
                    source.write_text(json.dumps({"classes": classes, "relations": relations}), encoding="utf-8")
                    result = subprocess.run(command + [str(source), str(output)],
                                            capture_output=True, encoding="utf-8", env=dict(os.environ, PYTHONUTF8="1"))
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(error, result.stderr)
                    self.assertFalse(output.exists())

    def test_source_link_cleaner_runs_from_both_upload_archives(self):
        cases = [
            ("https://example.org/article?utm_source=chatgpt.com", "https://example.org/article"),
            (
                "HTTPS://example.org/doc?id=A%2fb&tag=x&source=CHATGPT.COM&tag=y&empty=#page=2",
                "HTTPS://example.org/doc?id=A%2fb&tag=x&tag=y&empty=#page=2",
            ),
            (
                "https://example.org/page?source=book&utm%5fsource=chatgpt%2Ecom&source=chatgpt.com",
                "https://example.org/page?source=book",
            ),
            ("https://example.org/doc?source=library.example", "https://example.org/doc?source=library.example"),
            (
                "https://example.org/doc?utm_source=journal.example#?source=chatgpt.com",
                "https://example.org/doc?utm_source=journal.example#?source=chatgpt.com",
            ),
            ("https://doi.org/10.0000/example?source=chatgpt.com#ref", "https://doi.org/10.0000/example#ref"),
        ]
        for archive, prefix in ((SKILL_ZIP, NAME), (CLAUDE_ZIP, "skills/" + NAME)):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                with ZipFile(self.built / "dist" / archive) as package:
                    script = package.extract(f"{prefix}/scripts/rens_kildelenker.py", directory)
                result = subprocess.run(
                    [sys.executable, "-B", "-X", "utf8", script, *(url for url, _ in cases)],
                    cwd=directory, check=True, capture_output=True, encoding="utf-8",
                )
                self.assertEqual(result.stdout.splitlines(), [expected for _, expected in cases])

    def test_transcript_locations_in_all_archives(self):
        for archive in (CHATGPT_ZIP, CLAUDE_ZIP, SKILL_ZIP):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                with ZipFile(self.built / "dist" / archive) as package:
                    package.extractall(directory)
                skill = Path(directory) / (NAME if archive == SKILL_ZIP else "skills/" + NAME)
                examples = skill / "assets/research"
                command = [sys.executable, "-B", "-S", "-X", "utf8", skill / "scripts/sjekk_forskningslogg.py",
                           examples / "qualitative-ledger.json", "--json"]
                for source in ("P1", "P2", "P3"):
                    command.extend(["--source", source, examples / "qualitative-transcript.txt"])
                report = json.loads(subprocess.check_output(command, cwd=directory))
                self.assertEqual([m["line"] for m in report["matches"]], [2, 4, 6])
                self.assertEqual(report["review"], [])

    def test_selection_flow_and_incomplete_export_in_all_archives(self):
        for archive in (CHATGPT_ZIP, CLAUDE_ZIP, SKILL_ZIP):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with ZipFile(self.built / "dist" / archive) as package:
                    package.extractall(root)
                skill = root / (NAME if archive == SKILL_ZIP else "skills/" + NAME)
                source = skill / "assets/litteraturutvalg.json"
                command = [sys.executable, "-B", "-S", "-X", "utf8", skill / "scripts/sjekk_litteraturutvalg.py"]
                report = json.loads(subprocess.check_output([*command, source], cwd=root))
                self.assertEqual(report["review"], [])
                flow = report["flow"]
                self.assertEqual((flow["identified"], flow["exported"], flow["reports_sought"],
                                  flow["not_retrieved"], flow["reports_assessed"],
                                  flow["included_reports"], flow["included_studies"]), (7, 7, 4, 1, 3, 2, 1))
                changed = document(source)
                changed["searches"][0]["hits"] = 6
                plan = root / "incomplete.json"
                plan.write_text(json.dumps(changed), encoding="utf-8")
                incomplete = subprocess.run([*command, plan], cwd=root, capture_output=True, text=True)
                self.assertEqual(incomplete.returncode, 1, incomplete.stderr)
                result = json.loads(incomplete.stdout)
                self.assertEqual((result["flow"]["identified"], result["flow"]["exported"]), (9, 7))
                self.assertEqual(result["review"], ["A: 2 hits missing from export"])

    def test_research_tools_work_offline_from_both_upload_archives(self):
        for archive, prefix in ((SKILL_ZIP, NAME), (CLAUDE_ZIP, "skills/" + NAME)):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with ZipFile(self.built / "dist" / archive) as package:
                    package.extractall(root)
                skill = root / prefix
                assets = skill / "assets"

                def run(script, *args, code=0):
                    result = subprocess.run(
                        [sys.executable, "-B", "-S", "-X", "utf8", str(skill / "scripts" / script), *args],
                        cwd=root, encoding="utf-8", capture_output=True,
                    )
                    self.assertEqual(result.returncode, code, (script, result.stderr, result.stdout))
                    return result.stdout

                examples = assets / "research"
                plan = json.loads(run("sokeplan.py", examples / "plan.json"))
                self.assertEqual({q["status"] for q in plan["searches"]}, {"planned"})
                self.assertEqual({q["platform"] for q in plan["searches"]},
                                 {"Google Search", "Google Scholar", "PubMed"})
                web = json.loads(run("sjekk_forskningslogg.py", examples / "web-ledger.json", "--json", code=1))
                self.assertEqual(web["search_trace"]["known_overlap"]["Murphy-E1"], ["M", "U", "T", "D"])
                self.assertEqual(web["search_trace"]["status"]["planned"], ["db1"])
                self.assertIn("follow_up", web["search_trace"]["claims"][1]["different_basis"])
                ledger = examples / "notes-ledger.json"
                original = ledger.read_bytes()
                overview = run("dybdesok.py", ledger)
                self.assertEqual(len(json.loads(overview)["rounds"]), 8)
                self.assertEqual(json.loads(overview)["claims"][-1]["directions"][0]["status"], "opposite")
                self.assertNotIn("Urry", overview)
                self.assertNotIn("https://", overview)
                # Simulate a blocked follow-up in a copy, leaving the example intact.
                current = document(ledger)
                current["searches"][-1].update(status="blocked", date="2026-12-30", reason="No access")
                revised = root / "resumed.json"
                revised.write_text(json.dumps(current), encoding="utf-8")
                for lang, term in (("nb", "rettelse"), ("en", "replication")):
                    deep = json.loads(run("dybdesok.py", revised, "--previous", ledger, "--queries", lang))
                    self.assertEqual(deep["changes"]["new_blocks"], ["Index3"])
                    self.assertEqual(deep["changes"]["new_runs"], [])
                    self.assertEqual(deep["searches"]["planned"], [])
                    self.assertTrue(any(r["query"].endswith(term) for r in deep["drafts"]))
                    self.assertEqual({r["status"] for r in deep["drafts"]}, {"planned"})
                self.assertEqual(ledger.read_bytes(), original)
                repeated = json.loads(run("videotekst.py", examples / "seminar.srt",
                                          "--find", "We did not measure grades.", code=1))
                self.assertEqual(repeated["match"]["occurrences"], 2)
                timeline = json.loads(run("videotekst.py", examples / "seminar.vtt",
                                          "--compare", examples / "seminar-edited.vtt", code=1))
                self.assertEqual(timeline["comparison"]["status"], "varying")
                timed = json.loads(run("sjekk_forskningslogg.py", examples / "video-ledger.json",
                                       "--source", "V1", examples / "seminar.vtt", "--json"))
                self.assertEqual(timed["coverage"]["V1"]["checked"], "caption_text_only")
                self.assertEqual([row["status"] for row in timed["matches"]], ["exact", "exact"])
                self.assertEqual(timed["matches"][1]["ranges"][0]["start"], "00:00:07.250")

                selection = assets / "litteraturutvalg.json"
                result = json.loads(run("sjekk_litteraturutvalg.py", selection))
                self.assertEqual(result["reports_by_study"], {"kurs1": ["A1", "B3"]})
                ledger = run("sjekk_forskningslogg.py", assets / "ordlistebelegg.json", "--selection", selection)
                self.assertIn("2 sources, 2 claims, 0 review items", ledger)

                options = ["--selection", selection, "--source", "A1", assets / "ordliste-A1.txt",
                           "--source", "B3", assets / "ordliste-B3.txt", "--json"]
                checked = json.loads(run("sjekk_forskningslogg.py", assets / "ordlistebelegg.json", *options))
                self.assertEqual(checked["scope"], "source_files")
                self.assertEqual([m["status"] for m in checked["matches"]], ["exact"] * 3)
                self.assertEqual(sum(c["checked"] for c in checked["quantities"]), 3)
                edited = document(assets / "ordlistebelegg.json")
                claim = edited["claims"][0]
                claim["text"] = claim["text"].replace("9 av 14", "14 av 14")
                (root / "draft.json").write_text(json.dumps(edited), encoding="utf-8")
                mismatch = json.loads(run("sjekk_forskningslogg.py", "draft.json", *options, code=1))
                self.assertEqual(mismatch["quantities"][0]["unmatched"], [1])

                refs = root / "references.json"
                refs.write_text('[{"id": "one", "title": "Study"}]', encoding="utf-8")
                self.assertEqual(json.loads(run("sjekk_referanser.py", refs))["unique_ids"], 1)
                doi = assets / "doi"
                files = [doi / "kilder.json", "--crossref", doi / "crossref.json",
                         "--openalex", doi / "openalex.json"]
                summary = json.loads(run("sjekk_doi.py", *files, code=1))["summary"]
                self.assertEqual(summary, {
                    "selected": 3, "compared_all": 3, "incomplete": 0, "field_discrepancies": 1,
                    "retraction_signals": 1, "update_notices": 1,
                })
                one = json.loads(run("sjekk_doi.py", *files, "--id", "A"))
                self.assertEqual(one["online"], [])
                self.assertFalse(one["review"])
                plan = document(selection)
                plan["records"] = []
                (root / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
                imported = json.loads(run("klargjor_utvalg.py", "plan.json", "--export", "A", refs,
                                          "--output", "results.json"))
                self.assertEqual(imported["export_gaps"], {"A": 3, "B": 3})
                audit = json.loads(run("sjekk_litteraturutvalg.py", "results.json", code=1))
                self.assertEqual(audit["flow"]["pending_screen"], 1)

                stats = json.loads(run("beskriv_data.py", assets / "maalinger.csv", "--id", "enhet",
                                       "--paired", "før", "etter", "--delimiter", "semicolon", "--decimal", ","))
                self.assertEqual(stats["pairs"]["after_minus_before"]["mean"], 0.5)
                run("lag_intervallfigur.py", assets / "intervallfigur.json", "figure.svg")
                self.assertEqual(len(ElementTree.parse(root / "figure.svg").findall(".//{*}circle")), 4)

    def test_evidence_talk_runs_from_both_archives_and_preserves_existing_files(self):
        from pptx import Presentation

        for archive, prefix in ((SKILL_ZIP, NAME), (CLAUDE_ZIP, "skills/" + NAME)):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with ZipFile(self.built / "dist" / archive) as package:
                    package.extractall(root)
                skill = root / prefix
                scripts = skill / "scripts"
                source = skill / "assets/research/evidence-talk.json"
                builder = [sys.executable, "-E", "-B", "-X", "utf8", str(scripts / "lag_fagpresentasjon.py"),
                           str(source)]
                inspect = [sys.executable, "-E", "-B", "-S", str(scripts / "animate_powerpoint.py"), "inspect"]
                for mode in ("none", "fade", "morph"):
                    dest = root / (mode + ".pptx")
                    flags = [] if mode == "none" else ["--motion", mode]
                    result = subprocess.run([*builder, dest, *flags], cwd=root, check=True, capture_output=True)
                    self.assertIn(b"6 slides, 117 s", result.stdout)
                    report = json.loads(subprocess.check_output([*inspect, dest], cwd=root))["slides"]
                    effects = [s["transition_info"] for s in report if s["has_transition"]]
                    self.assertEqual([e["effect"] for e in effects], [] if mode == "none" else [mode])
                    if mode == "morph":
                        self.assertEqual(report[2]["transition_info"]["fallback"], "fade")
                        self.assertEqual(report[2]["morph_pairs"], {"!!Delayed": "candidate"})
                    deck = Presentation(dest)
                    self.assertEqual(deck.slides[3].shapes[1].chart.series[0].values, (59, 54, 53, 50))
                    self.assertIn("10.1002/acp.3899", deck.slides[2].notes_slide.notes_text_frame.text)
                    with ZipFile(dest) as z:
                        self.assertIsNone(z.testzip())
                        self.assertTrue(any(p.startswith("ppt/embeddings/") and p.endswith(".xlsx")
                                            for p in z.namelist()))
                before = dest.read_bytes()
                rejected = subprocess.run([*builder, dest], cwd=root, capture_output=True)
                self.assertNotEqual(rejected.returncode, 0)
                self.assertEqual(dest.read_bytes(), before)

    def test_compare_a_rubric_revision_from_both_installs(self):
        for archive, prefix in ((SKILL_ZIP, NAME), (CLAUDE_ZIP, "skills/" + NAME)):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with ZipFile(self.built / "dist" / archive) as package:
                    package.extractall(root)
                skill = root / prefix
                sample = skill / "assets/reasoning"
                before = {p: p.read_bytes() for p in sample.iterdir()}
                cmd = [sys.executable, "-B", "-S", "-X", "utf8", str(skill / "scripts/sjekk_innlevering.py"),
                       str(sample / "pilot-after.md"), "--requirements", str(sample / "pilot-after.json"),
                       "--previous", str(sample / "pilot-before.md"), str(sample / "pilot-before.json"), "--complete"]
                revision = json.loads(subprocess.check_output(cmd, cwd=root))
                self.assertEqual([r["to"] for r in revision["revision"]["changed"]], ["met", "met"])
                self.assertEqual(revision["review"], [])
                self.assertNotIn("volunteers", json.dumps(revision))
                stale = root / "missing-argument.md"
                text = (sample / "pilot-after.md").read_text(encoding="utf-8")
                stale.write_text(text.replace("The smaller invitation list changed the denominator.", ""),
                                 encoding="utf-8")
                cmd[6] = str(stale)
                run = subprocess.run(cmd, cwd=root, capture_output=True, encoding="utf-8")
                self.assertEqual(run.returncode, 1, run.stderr)
                finding = json.loads(run.stdout)["criteria"]["Measure"]
                self.assertEqual((finding["recorded"], finding["status"]), ("met", "unknown"))
                self.assertIn("reasoning", finding["unlocated"])
                self.assertEqual(before, {p: p.read_bytes() for p in sample.iterdir()})

    def test_submission_example_reports_the_draft_and_rechecks_the_revision(self):
        for archive, prefix in ((SKILL_ZIP, NAME), (CLAUDE_ZIP, "skills/" + NAME)):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with ZipFile(self.built / "dist" / archive) as package:
                    package.extractall(root)
                skill = root / prefix
                sample = skill / "assets/innlevering"
                script = skill / "scripts/sjekk_innlevering.py"
                before = {name: path.read_bytes() for name, path in inventory(sample).items()}
                for filename, count, code in (("utkast.md", 55, 1), ("revidert.md", 94, 0)):
                    cmd = [sys.executable, "-B", "-S", "-X", "utf8", str(script), str(sample / filename),
                           "--requirements", str(sample / "krav.json"), "--complete"]
                    run = subprocess.run(cmd, cwd=root, capture_output=True, encoding="utf-8")
                    self.assertEqual(run.returncode, code, run.stderr)
                    report = json.loads(run.stdout)
                    self.assertEqual(report["words"]["count"], count)
                    self.assertEqual(report["criteria"]["K1"]["quote"], "exact")
                    errors = {row["code"] for row in report["review"]}
                    self.assertEqual(errors, {"draft_marker", "caption_unseen", "mention_unseen",
                                              "words_below"} if code else set())
                    self.assertNotIn("semester", run.stdout)
                self.assertEqual(before, {name: path.read_bytes() for name, path in inventory(sample).items()})

    def test_english_and_norwegian_submission_notes_from_every_upload(self):
        for archive, prefix in ((SKILL_ZIP, NAME), (CHATGPT_ZIP, "skills/" + NAME),
                                (CLAUDE_ZIP, "skills/" + NAME)):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with ZipFile(self.built / "dist" / archive) as package:
                    package.extractall(root)
                skill = root / prefix
                sample = skill / "assets/innlevering"
                for language, wording in (("en", "Words below the minimum"),
                                          ("nb", "Ord under minstekravet")):
                    with self.subTest(language=language):
                        run = subprocess.run(
                            [sys.executable, "-B", "-S", "-X", "utf8",
                             str(skill / "scripts/sjekk_innlevering.py"), str(sample / "utkast.md"),
                             "--requirements", str(sample / "krav.json"), "--complete", "--text", language],
                            cwd=root, capture_output=True, encoding="utf-8")
                        self.assertEqual(run.returncode, 1, run.stderr)
                        self.assertIn(wording + " · 25", run.stdout)

    def test_expression_diagnostics_from_every_upload(self):
        for archive, prefix in ((SKILL_ZIP, NAME), (CHATGPT_ZIP, "skills/" + NAME),
                                (CLAUDE_ZIP, "skills/" + NAME)):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with ZipFile(self.built / "dist" / archive) as package:
                    package.extractall(root)
                skill = root / prefix
                original, revision, phrases = (root / name for name in
                                               ("private-original.txt", "private-revision.txt", "private-phrases.json"))
                original.write_text("9 mg and 9 mg", encoding="utf-8")
                revision.write_text("9 mg", encoding="utf-8")
                phrases.write_text('["9 mg"]', encoding="utf-8")
                cmd = [sys.executable, "-B", "-S", "-X", "utf8", str(skill / "scripts/sjekk_uttrykk.py"),
                       str(original), str(revision), str(phrases)]
                for options, expected in (([], "ERROR index=0 original_count=2 revised_count=1"),
                                          (["--text", "en"], "ERROR index=0 original_count=2 revised_count=1"),
                                          (["--text", "nb"], "FEIL indeks=0 antall_original=2 antall_revisjon=1")):
                    with self.subTest(options=options):
                        result = subprocess.run(cmd + options, cwd=root, capture_output=True, encoding="utf-8")
                        self.assertEqual(result.returncode, 1, result.stderr)
                        self.assertEqual(result.stdout.strip(), expected)
                        self.assertNotIn("private", result.stdout + result.stderr)

    def test_both_installs_check_the_four_styles_without_an_external_renderer(self):
        for archive, prefix in ((SKILL_ZIP, NAME), (CLAUDE_ZIP, "skills/" + NAME)):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with ZipFile(self.built / "dist" / archive) as package:
                    package.extractall(root)
                skill = root / prefix
                refs = skill / "assets/referansestil/kilder.json"
                for style in ("apa7", "harvard", "ieee", "vancouver"):
                    cmd = [sys.executable, "-B", "-S", "-X", "utf8", str(skill / "scripts/sjekk_referanser.py"),
                           str(refs), "--style", style]
                    report = json.loads(subprocess.check_output(cmd, cwd=root))
                    self.assertEqual(report["style"]["key"], style)
                    self.assertEqual(report["review"], [])
                    self.assertEqual(report["sequence"]["basis"], "example_list_order")
                    self.assertNotIn("preview", report)

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc is optional")
    def test_markdown_to_editable_bibliography_from_both_installs(self):
        from docx import Document

        for archive, prefix in ((SKILL_ZIP, NAME), (CLAUDE_ZIP, "skills/" + NAME)):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with ZipFile(self.built / "dist" / archive) as package:
                    package.extractall(root)
                skill = root / prefix
                sample = skill / "assets/referansestil"
                output = root / "My references.docx"
                cmd = [sys.executable, "-B", "-X", "utf8", str(skill / "scripts/sjekk_referanser.py"),
                       str(sample / "kilder.json"), "--markdown", str(sample / "manus.md"),
                       "--style", "ieee", "--language", "en", "--bibliography-out", str(output)]
                report = json.loads(subprocess.check_output(cmd, cwd=root))
                self.assertTrue(report["bibliography_written"])
                self.assertEqual(report["sequence"]["basis"], "document")
                rows = report["preview"]
                self.assertEqual([c["text"] for c in rows["citations"]], ["[1]", "[2]", "[3]", "[1]"])
                doc = Document(output)
                self.assertEqual(doc.paragraphs[0].text, "References")
                self.assertEqual([p.text.split() for p in doc.paragraphs[1:]],
                                 [item["text"].split() for item in rows["bibliography"]])

    def test_pdf_passages_are_checked_by_both_installed_ledgers(self):
        from reportlab.pdfgen.canvas import Canvas

        for archive, prefix in ((SKILL_ZIP, NAME), (CLAUDE_ZIP, "skills/" + NAME)):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with ZipFile(self.built / "dist" / archive) as package:
                    package.extractall(root)
                skill = root / prefix
                data = document(skill / "assets/ordlistebelegg.json")
                data["sources"] = data["sources"][:1]
                data["claims"] = data["claims"][:1]
                evidence = data["claims"][0]["evidence"][0]
                pdf = Canvas(str(root / "proof.pdf"), invariant=1)
                pdf.drawString(48, 730, "Cover")
                pdf.showPage()
                pdf.drawString(48, 730, evidence["quote"])
                pdf.save()
                for page, expected, status in [(1, 1, "wrong_page"), (2, 0, "exact")]:
                    evidence["page"] = page
                    (root / "claims.json").write_text(json.dumps(data), encoding="utf-8")
                    result = subprocess.run(
                        [sys.executable, "-B", "-X", "utf8", str(skill / "scripts/sjekk_forskningslogg.py"),
                         "claims.json", "--source", "A1", "proof.pdf", "--json"],
                        cwd=root, capture_output=True, encoding="utf-8",
                    )
                    self.assertEqual(result.returncode, expected, result.stderr)
                    self.assertEqual(json.loads(result.stdout)["matches"][0]["status"], status)

    def test_office_trial_can_use_the_packaged_report_builder_in_both_formats(self):
        from tools import office_trial, outcomes
        for archive, prefix in ((SKILL_ZIP, NAME), (CLAUDE_ZIP, "skills/" + NAME)):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with ZipFile(self.built / "dist" / archive) as package:
                    package.extractall(root)
                skill = root / prefix
                source = root / "times.json"
                source.write_text(json.dumps({
                    "language": "en", "title": "Lab measurements", "source": "User-supplied times",
                    "unit": "minutes", "category": "Trial", "series": ["Time"], "missing": "blank",
                    "rows": [["A", 8], ["B", None], ["C", 13], ["D", 0]],
                }), encoding="utf-8")
                for filename in office_trial.NAMES:
                    subprocess.run([sys.executable, "-B", "-X", "utf8", str(skill / "scripts/lag_rapport.py"),
                                    str(source), str(root / filename)], cwd=root, check=True, capture_output=True)
                probe = office_trial.inspect(root)
                self.assertTrue(outcomes.validate_artifacts(probe), probe)

    def test_replay_public_index_trial_offline_from_both_uploads(self):
        for archive, prefix in ((SKILL_ZIP, NAME), (CLAUDE_ZIP, "skills/" + NAME)):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with ZipFile(self.built / "dist" / archive) as package:
                    package.extractall(root)
                skill = root / prefix
                sample = skill / "assets/research"
                output = root / "new.json"
                run = subprocess.run([sys.executable, "-S", "-B", "-X", "utf8",
                                      str(skill / "scripts/scholarly_search.py"), str(sample / "index-trial.json"),
                                      "--ledger", str(sample / "notes-ledger.json"), "--output", str(output),
                                      "--replay-series"], capture_output=True, cwd=root, check=True)
                self.assertEqual(json.loads(run.stdout)["added"], 14)
                self.assertTrue(all(row["retrieval"]["replay"] for row in document(output)["searches"][-5:]))

    def test_visual_reading_from_both_uploads_works_without_ocr_and_detects_a_lost_sign(self):
        from tools.scan_trial import build
        for archive, prefix in ((SKILL_ZIP, NAME), (CLAUDE_ZIP, "skills/" + NAME)):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with ZipFile(self.built / "dist" / archive) as package:
                    package.extractall(root)
                sample = root / prefix / "assets/research"
                source = root / "study.pdf"
                build(source)

                def run(name, *args, expected=0):
                    cmd = [sys.executable, "-S", "-B", "-X", "utf8", root / prefix / "scripts" / name, *args]
                    proc = subprocess.run(cmd, capture_output=True, cwd=root)
                    self.assertEqual(proc.returncode, expected, proc.stderr or proc.stdout)
                    return json.loads(proc.stdout)

                stats = run("scan_source.py", source, "--plan", sample / "scan-plan.json",
                            "--output", "private", expected=1)
                self.assertEqual((stats["pages"], stats["regions"], stats["crops"]), (2, 4, 0))
                form = document(root / "private/review-form.json")
                readings = {"timing": "−1.5", "flow": "Twelve respondents did not complete a timed trial."}
                form["regions"] = [row for row in form["regions"] if row["id"] in readings]
                for row in form["regions"]:
                    row.update(visually_checked=True, excerpt=readings[row["id"]])
                    row["checks"] = {key: "Simulated reader check of " + key for key in row["checks"]}
                manual = root / "completed.json"
                manual.write_text(json.dumps(form), encoding="utf-8")
                run("scan_source.py", source, "--finalize", "private/scan.json",
                    "--review", manual, "--output", "checked.json")
                binding = ["--source", "Cohort", "checked.json"]
                book = sample / "scan-ledger.json"
                report = run("sjekk_forskningslogg.py", book, *binding, "--json", expected=1)
                self.assertEqual(report["review"], ["No executed searches recorded"])
                self.assertEqual(report["coverage"]["Cohort"]["unreviewed_regions"], 2)
                self.assertEqual([m["pages"] for m in report["matches"]], [[1], [2]])
                self.assertTrue(all(m["status"] == "exact" for m in report["matches"]))
                altered = document(book)
                altered["claims"][0]["evidence"][0]["quote"] = "1.5"
                (root / "changed.json").write_text(json.dumps(altered), encoding="utf-8")
                result = run("dybdesok.py", "changed.json", *binding)
                self.assertEqual([row["state"] for row in result["claims"]], ["unresolved", "reported_support"])

    def test_route_study_and_local_checker_work_together_from_both_archives(self):
        for archive, prefix in ((SKILL_ZIP, NAME), (CLAUDE_ZIP, "skills/" + NAME)):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with ZipFile(self.built / "dist" / archive) as package:
                    package.extractall(root)
                skill = root / prefix
                cmd = [sys.executable, "-E", "-B", "-X", "utf8"]
                target = root / "classroom.pptx"
                run = subprocess.run([*cmd, skill / "scripts/lag_fagpresentasjon.py",
                                      skill / "assets/research/route-study.json", target, "--motion", "morph"],
                                     cwd=root, capture_output=True, check=True)
                self.assertIn(b"9 slides, 170 s", run.stdout)
                audit = subprocess.run([*cmd, skill / "scripts/check_slides.py", target],
                                       cwd=root, capture_output=True, check=True)
                data = json.loads(audit.stdout)
                self.assertFalse(data["issues"])
                self.assertFalse(data["rendered"])
                self.assertEqual(data["shapes"], 44)

    def test_practice_from_both_uploads_reveals_one_item_then_exports_only_requested_files(self):
        from pypdf import PdfReader
        for archive, prefix in ((SKILL_ZIP, NAME), (CLAUDE_ZIP, "skills/" + NAME)):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with ZipFile(self.built / "dist" / archive) as package:
                    package.extractall(root)
                skill = root / prefix
                plan = skill / "assets/research/practice.json"
                before = inventory(root)

                def practice(*args, pdf=False):
                    command = [sys.executable, "-B", "-X", "utf8", *([] if pdf else ["-S"]),
                               skill / "scripts/practice.py", plan, *args]
                    result = subprocess.run(command, cwd=root, encoding="utf-8", capture_output=True, timeout=60)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    return result.stdout

                self.assertEqual(practice("--ask", "A1").strip(), document(plan)["items"][1]["prompt"])
                self.assertEqual(practice("--hint", "A1").strip(), document(plan)["items"][1]["hint"])
                answer = json.loads(practice("--answer", "A1"))
                self.assertIn("24/36", answer["alternatives"])
                self.assertIn("Figure 1", answer["evidence"][0])
                self.assertNotIn("answer", json.loads(practice("--answer", "U1")))
                self.assertEqual(before, inventory(root))
                pack = root / "study"
                report = json.loads(practice("--export", pack, "--pdf", "--key", "--cards", "--template", pdf=True))
                self.assertEqual(report["omitted_unresolved"], 1)
                self.assertEqual(set(inventory(pack)), {"anki.csv", "quizlet.tsv", "questions.md", "answers.md",
                                                        "questions.pdf", "answers.pdf", "attempts.json"})
                for name in ("anki.csv", "quizlet.tsv"):
                    self.assertEqual((pack / name).read_text(encoding="utf-8"),
                                     (ROOT / "docs/practice" / name).read_text(encoding="utf-8"))
                self.assertNotIn("Two thirds", (pack / "questions.md").read_text(encoding="utf-8"))
                self.assertNotIn("Two thirds", PdfReader(pack / "questions.pdf").pages[0].extract_text())
                self.assertIn("Two thirds", PdfReader(pack / "answers.pdf").pages[0].extract_text())
                self.assertEqual(document(pack / "attempts.json")["attempts"], [])
                result = root / "revision"
                practice("--review", plan.with_name("attempts.json"), "--as-of", "2026-09-15", "--output", result,
                         "--spaced")
                self.assertEqual(set(inventory(result)), {"errors.csv", "progress.json", "review.csv"})
                rows = document(result / "progress.json")["items"]
                self.assertEqual([r["state"] for r in rows], ["independent", "helped", "independent",
                                                           "unattempted", "unresolved"])
                self.assertNotIn("U1", (result / "review.csv").read_text(encoding="utf-8"))

    def test_report_generator_runs_from_both_upload_archives(self):
        for archive, prefix in ((SKILL_ZIP, NAME), (CLAUDE_ZIP, "skills/" + NAME)):
            with self.subTest(archive=archive), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with ZipFile(self.built / "dist" / archive) as package:
                    package.extractall(root)
                skill = root / prefix
                output = root / "report"
                subprocess.run(
                    [sys.executable, "-B", "-X", "utf8", str(skill / "scripts/lag_rapport.py"),
                     str(skill / "assets/rapport-eksempel.json"), str(output)],
                    cwd=root, check=True, capture_output=True,
                )
                self.assertEqual({p.name for p in output.iterdir()}, {"rapport.docx", "rapport.xlsx", "rapport.pdf"})
                for name, part in (("rapport.docx", "word/document.xml"), ("rapport.xlsx", "xl/workbook.xml")):
                    with ZipFile(output / name) as package:
                        self.assertIsNone(package.testzip())
                        self.assertIn(part, package.namelist())
                self.assertTrue((output / "rapport.pdf").read_bytes().startswith(b"%PDF-"))

    def test_reproducible_build_and_rejection_of_stale_or_missing_resources(self):
        with tempfile.TemporaryDirectory() as directory:
            checkout = Path(directory) / "checkout"
            shutil.copytree(self.built, checkout)
            dist = checkout / "dist"
            expected = {name: p.read_bytes() for name, p in inventory(dist).items()}
            shutil.rmtree(dist)
            (checkout / "skills" / NAME / "scripts/pixel_art.py").unlink()
            run_build(checkout)
            self.assertEqual({name: p.read_bytes() for name, p in inventory(dist).items()}, expected)
            run_build(checkout, "--check")
            version = checkout / "skills" / NAME / "VERSION"
            version.write_text("0.0.0\n", encoding="ascii")
            stale = run_build(checkout, "--check", check=False)
            self.assertNotEqual(stale.returncode, 0)
            self.assertIn("VERSION", stale.stderr)
            run_build(checkout)
            self.assertEqual(version.read_bytes(), (MAIN / "VERSION").read_bytes())
            (dist / SKILL_ZIP).write_bytes(b"stale")
            self.assertNotEqual(run_build(checkout, "--check", check=False).returncode, 0)
            run_build(checkout)
            extra = dist / "retired.skill"
            extra.write_bytes(b"stray")
            self.assertNotEqual(run_build(checkout, "--check", check=False).returncode, 0)
            self.assertTrue(extra.exists())
            extra.unlink()
            references = checkout / "skills" / NAME / "references"
            for path in (references / "oppgaveforstaelse.md", references / "spillutvikling/godot.md",
                         references / "spillutvikling/LICENSE.txt", references / "spillutvikling/NOTICE.txt",
                         references / "third-party-notices.md",
                         checkout / "skills" / NAME / "assets/csl/ATTRIBUTION.md"):
                with self.subTest(missing=path.name):
                    content = path.read_bytes()
                    path.unlink()
                    result = run_build(checkout, check=False)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(path.name, result.stderr)
                    path.write_bytes(content)

    def test_behavior_cases_route_to_existing_references(self):
        available = {p.relative_to(MAIN).as_posix() for p in (MAIN / "references").rglob("*.md")}
        suite = document(MAIN / "evals/evals.json")
        self.assertEqual(suite["skill_name"], NAME)
        self.assertEqual([case["id"] for case in suite["evals"]], list(range(1, 105)))
        for case in suite["evals"]:
            self.assertTrue(case["prompt"] and case["expected_output"] and case["expectations"])
            self.assertEqual(bool(case["references"]), case.get("expect_skill", NAME) == NAME)
            self.assertTrue(set(case["references"]).issubset(available))
            for path in case["files"]:
                resource = (MAIN / path).resolve()
                self.assertTrue(resource.is_relative_to(MAIN) and resource.is_file(), path)
        trials = document(ROOT / "tests/workflows.json")
        self.assertEqual(len(trials["explicit"]), 68)
        self.assertEqual(len(trials["selection"]), 55)
        self.assertEqual(sum(row["expect"] is None for row in trials["selection"]), 4)
        self.assertEqual({row["language"] for row in trials["explicit"]},
                         {"nb", "nn", "en", "fr", "de", "pt", "es"})
        for cases in (suite["evals"], trials["explicit"], trials["selection"]):
            prompts = [row["prompt"].strip() for row in cases]
            self.assertNotIn("", prompts)
            self.assertEqual(len(prompts), len(set(prompts)), "Duplicate prompt within a suite")
            for row in cases:
                self.assertEqual(len(row["references"]), len(set(row["references"])), row["prompt"])
        covered = set()
        for row in trials["explicit"]:
            self.assertEqual(row["skill"], NAME)
            self.assertTrue(row["prompt"] and row["check"] and row["references"])
            covered.update(row["references"])
        self.assertEqual(covered, available - {"references/arbeidsgrunnlag.md"})
        for row in trials["selection"]:
            self.assertIn(row["expect"], {NAME, None})
            self.assertEqual(bool(row["references"]), row["expect"] == NAME)
            self.assertTrue(row["prompt"] and set(row["references"]).issubset(available))
        self.assertEqual(trials["missing"]["skill"], NAME)
        self.assertEqual(trials["missing"]["references"], ["references/kildekontroll.md"])
        self.assertTrue(trials["missing"]["prompt"] and trials["missing"]["expect"])
