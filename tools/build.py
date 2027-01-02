"""Build or verify one academic skill and three reproducible upload archives."""
import argparse
import io
import json
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile
from zipfile import ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
MAIN = SKILLS / "academic-skill"
DIST = ROOT / "dist"
CATALOG = json.loads((ROOT / "tools/catalog.json").read_text(encoding="utf-8"))
LAB_RESOURCES = {
    "academic-pixel-art": ("references/pikselkunst.md", "scripts/pixel_art.py"),
    "academic-drawio": ("assets/kildearbeid.json", "scripts/make_drawio.py"),
    "academic-uml": (
        "assets/innlevering-sekvens.puml",
        "assets/klassediagram.json",
        "assets/klassediagram.puml",
        "assets/utkast-tilstand.mmd",
        "references/uml-notasjon.md",
        "scripts/make_class_diagram.py",
        "scripts/render_plantuml.py",
    ),
}


def json_bytes(document):
    return (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode()


def read_bytes(path):
    data = path.read_bytes()
    if path.suffix in {".ps1", ".md", ".txt", ".yaml", ".json", ".py", ".mmd", ".puml", ".css", ".tex", ".bib", ".csv", ".csl", ".srt", ".vtt"}:
        return data.replace(b"\r\n", b"\n")
    return data


def archive(entries):
    output = io.BytesIO()
    with ZipFile(output, "w", compression=ZIP_STORED) as package:
        for name, content in sorted(entries.items()):
            info = ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            package.writestr(info, content, compress_type=ZIP_STORED)
    return output.getvalue()


def generated_files():
    manifest = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
    name = manifest["name"]
    if name != MAIN.name or set(CATALOG) != {name}:
        raise ValueError("The plugin, catalog and skill directory must all identify academic-skill")
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", manifest["version"]):
        raise ValueError("Expected a numeric major.minor.patch version in plugin.json")
    yield MAIN / "VERSION", (manifest["version"] + "\n").encode("ascii")
    identity = {k: manifest[k] for k in ("name", "version", "description", "author", "homepage", "repository", "keywords")}
    interface = manifest["extensions"]["com.openai"]["interface"]
    yield ROOT / ".codex-plugin/plugin.json", json_bytes(dict(identity, skills="./skills/", interface=interface))
    yield ROOT / ".claude-plugin/plugin.json", json_bytes(identity)
    yield ROOT / ".claude-plugin/marketplace.json", json_bytes({
        "name": "academic-tools", "description": manifest["description"], "owner": {"name": manifest["author"]["name"]},
        "plugins": [{"name": name, "source": "./", "description": manifest["description"]}],
    })
    yield ROOT / ".agents/plugins/marketplace.json", json_bytes({
        "name": "academic-tools", "interface": {"displayName": interface["displayName"]},
        "plugins": [{
            "name": name, "source": {"source": "local", "path": "./"},
            "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"}, "category": interface["category"],
        }],
    })
    entry = CATALOG[name]
    fields = {key: entry[key] for key in ("display_name", "short_description")}
    fields["default_prompt"] = f"Use ${name}. {entry['prompt_en']}"
    metadata = "interface:\n" + "".join(
        "  " + key + ": " + json.dumps(value, ensure_ascii=False) + "\n" for key, value in fields.items()
    )
    yield MAIN / "agents/openai.yaml", (metadata + "policy:\n  allow_implicit_invocation: true\n").encode()
    # The standalone lab folders are the source for assets used by both installs.
    for lab, resources in LAB_RESOURCES.items():
        for resource in resources:
            yield MAIN / resource, read_bytes(ROOT / "labs" / lab / resource)


def distributions(generated):
    paths = {MAIN / rel for rel in (
        "SKILL.md",
        "scripts/check_updates.py",
        "scripts/curriculum.py",
        "scripts/learning_profile.py",
        "scripts/voice_review.py",
        "assets/voice-example.json",
        "scripts/search_lab.py",
        "assets/code/LowerBound.java",
        "assets/code/lower-bound.mjs",
        "assets/code/paired.R",
        "assets/code/paired.sql",
        "assets/code/scores.csv",
        "assets/code/search-talk.json",
        "assets/curriculum.json",
        "assets/udir.json",
        "scripts/devin.py",
        "assets/devin.json",
        "scripts/litteraturliste_docx.py",
        "assets/referansestil/kilder.json",
        "assets/referansestil/manus.md",
        "scripts/stilvisning.py",
        "scripts/stildata.py",
        "scripts/referansestil.py",
        "assets/csl/apa.csl",
        "assets/csl/harvard-cite-them-right.csl",
        "assets/csl/ieee.csl",
        "assets/csl/nlm-citation-sequence.csl",
        "assets/csl/ATTRIBUTION.md",
        "assets/innlevering/utkast.md",
        "assets/innlevering/revidert.md",
        "assets/innlevering/krav.json",
        "scripts/innleveringsrapport.py",
        "scripts/rubric_scores.py",
        "assets/rubric-example.json",
        "scripts/wordkontroll.py",
        "scripts/manuskontroll.py",
        "scripts/innleveringskrav.py",
        "scripts/innleveringsfil.py",
        "scripts/sjekk_innlevering.py",
        "scripts/sjekk_uttrykk.py",
        "scripts/videotekst.py",
        "assets/research/qualitative-transcript.txt",
        "assets/research/qualitative-ledger.json",
        "assets/research/evidence-talk.json",
        "assets/research/close-reading.json",
        "assets/research/video-ledger.json",
        "assets/research/seminar.vtt",
        "assets/research/seminar-edited.vtt",
        "assets/research/seminar.srt",
        "scripts/sokeplan.py",
        "scripts/sokespor.py",
        "scripts/dybdesok.py",
        "assets/research/web-ledger.json",
        "assets/research/notes-ledger.json",
        "assets/research/notes-report.md",
        "assets/research/plan.json",
        "scripts/sjekk_forskningslogg.py",
        "scripts/forskningsdata.py",
        "scripts/kildetekst.py",
        "scripts/tallbelegg.py",
        "scripts/sjekk_litteraturutvalg.py",
        "scripts/klargjor_utvalg.py",
        "scripts/sjekk_referanser.py",
        "scripts/sjekk_doi.py",
        "scripts/doidata.py",
        "scripts/doioppslag.py",
        "scripts/beskriv_data.py",
        "scripts/follow_up.py",
        "scripts/rens_kildelenker.py",
        "scripts/animate_powerpoint.py",
        "scripts/lag_fagpresentasjon.py",
        "scripts/figure_labels.py",
        "scripts/lag_intervallfigur.py",
        "scripts/bygg_latex.py",
        "scripts/lag_rapport.py",
        "scripts/report_labels.py",
        "scripts/rapport_docx.py",
        "scripts/rapport_xlsx.py",
        "scripts/rapport_pdf.py",
        "assets/rapport-eksempel.json",
        "assets/forskningslogg.json",
        "assets/litteraturutvalg.json",
        "assets/maalinger.csv",
        "assets/ordlistebelegg.json",
        "assets/ordliste-A1.txt",
        "assets/ordliste-B3.txt",
        "assets/doi/kilder.json",
        "assets/doi/crossref.json",
        "assets/doi/openalex.json",
        "assets/fagpresentasjon.json",
        "assets/intervallfigur.json",
        "assets/latex/manuskript.tex",
        "assets/latex/resultater.tex",
        "assets/latex/kilder.bib",
        "assets/powerpoint-animasjonsplan.json",
        "assets/utskrift.css",
        "assets/reasoning/pilot-before.md",
        "assets/reasoning/pilot-after.md",
        "assets/reasoning/pilot-before.json",
        "assets/reasoning/pilot-after.json",
        "scripts/scholarly_index.py",
        "scripts/scholarly_fetch.py",
        "scripts/scholarly_ledger.py",
        "scripts/scholarly_search.py",
        "assets/research/index-trial.json",
        "assets/research/index-request.json",
        "scripts/scan_evidence.py",
        "scripts/local_ocr.py",
        "scripts/windows_ocr.ps1",
        "scripts/scan_source.py",
        "assets/research/scan-plan.json",
        "assets/research/scan-ledger.json",
        "scripts/slide_layouts.py",
        "scripts/lesson_slides.py",
        "assets/research/route-study.json",
        "scripts/check_slides.py",
        "scripts/practice.py",
        "assets/research/practice.json",
        "scripts/practice_files.py",
        "scripts/practice_print.py",
        "scripts/practice_review.py",
        "assets/research/attempts.json",
        "evals/evals.json",
    )}
    paths.update(path for path in (MAIN / "references").rglob("*")
                 if path.is_file() and path.suffix in {".md", ".txt"})
    paths.update(path for path in generated if path.is_relative_to(MAIN))
    notices = (
        "assets/csl/ATTRIBUTION.md",
        "references/spillutvikling/LICENSE.txt",
        "references/spillutvikling/NOTICE.txt",
        "references/third-party-notices.md",
    )
    for notice in notices:
        if MAIN / notice not in paths:
            raise ValueError(f"Missing packaged notice: {notice}")
    content = {p: generated[p] if p in generated else read_bytes(p) for p in sorted(paths)}
    for document in (p for p in paths if p.suffix == ".md"):
        for link in re.findall(r"\]\(([^ )]+)\)", content[document].decode("utf-8")):
            if link.startswith(("#", "https://", "http://")):
                continue
            linked = (document.parent / link.partition("#")[0]).resolve()
            if linked not in content:
                raise ValueError(f"Missing packaged resource: {document.relative_to(ROOT)} -> {link}")
    standalone = {p.relative_to(SKILLS).as_posix(): data for p, data in content.items()}
    yield DIST / "academic-skill.zip", archive(standalone)
    plugin_files = {"skills/" + name: data for name, data in standalone.items()}
    chatgpt = {
        **plugin_files,
        "plugin.json": read_bytes(ROOT / "plugin.json"),
        "assets/icon.png": read_bytes(ROOT / "assets/icon.png"),
    }
    yield DIST / "academic-skill-chatgpt-plugin.zip", archive(chatgpt)
    claude = {**plugin_files, ".claude-plugin/plugin.json": generated[ROOT / ".claude-plugin/plugin.json"]}
    yield DIST / "academic-skill-claude-plugin.zip", archive(claude)


def write_output(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as staged:
        temporary = Path(staged.name)
        try:
            staged.write(data)
        except BaseException:
            staged.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def build(check=False):
    generated = dict(generated_files())
    expected = {**generated, **dict(distributions(generated))}
    extras = {p for p in SKILLS.iterdir() if p.is_dir() and p != MAIN}
    extras.update(p for p in DIST.glob("*") if p not in expected)
    if extras:
        return ["Unexpected: " + str(p.relative_to(ROOT)) for p in sorted(extras)]
    errors = []
    for path, data in expected.items():
        if path.is_file() and read_bytes(path) == data:
            continue
        if check:
            errors.append("Stale or missing: " + str(path.relative_to(ROOT)))
        else:
            write_output(path, data)
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare generated files and archives without writing")
    try:
        issues = build(parser.parse_args().check)
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
    if issues:
        sys.exit("\n".join(issues))
    print("Verified academic-skill and all upload archives.")
