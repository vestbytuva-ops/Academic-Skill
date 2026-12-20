"""Render local CSL examples with Pandoc's embedded citeproc, in a temporary directory."""

import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from referansestil import STYLES
from stildata import prepare

TIMEOUT = 45


def pandoc(executable, folder, options, content):
    """Never run filters, user-supplied arguments or document commands."""
    try:
        result = subprocess.run(
            [executable, "--sandbox", "--fail-if-warnings", "--data-dir=.", *options],
            input=content, cwd=folder, capture_output=True, timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        raise ValueError("Pandoc took too long. Try a smaller reference list.") from None
    if result.returncode:
        raise ValueError("Pandoc could not format the references. Check the CSL data and Pandoc version.")
    return result.stdout


def as_document(content):
    try:
        doc = json.loads(content)
    except ValueError:
        raise ValueError("Invalid JSON from Pandoc") from None
    if not isinstance(doc, dict) or not isinstance(doc.get("blocks"), list) or not doc.get("pandoc-api-version"):
        raise ValueError("Incomplete Pandoc document")
    return doc


def stage_style(style, destination):
    """Make implicit CSL name nodes explicit for older citeproc implementations."""
    if style != STYLES["vancouver"]:
        shutil.copyfile(style.file, destination)
        return
    # Pandoc 3.1 otherwise prints given names first and skips initialization.
    # Spell out the CSL default on the temporary copy only. Preserve credits.
    markup = style.file.read_text(encoding="utf-8")
    for role in ("author", "editor", "collection-editor"):
        tag = f'<names variable="{role}">'
        if markup.count(tag) != 1:
            raise ValueError("Check Vancouver name handling against the bundled style")
        markup = markup.replace(tag, tag + "<!-- Academic Skill: explicit CSL default --><name/>")
    destination.write_text(markup, encoding="utf-8")


def render(items, document, report, language):
    trial, bibliography, keys = prepare(items, document, report, language)
    exe = shutil.which("pandoc")
    if not exe:
        raise ValueError("Install Pandoc with citeproc or run the style checks without a preview")
    style = STYLES[report["style"]["key"]]
    with TemporaryDirectory() as temporary:
        folder = Path(temporary)
        version = as_document(pandoc(exe, folder, ["--from=markdown", "--to=json"], b""))
        trial["pandoc-api-version"] = version["pandoc-api-version"]
        (folder / "list.json").write_text(json.dumps(bibliography, allow_nan=False), encoding="utf-8")
        stage_style(style, folder / "style.csl")
        options = ["--from=json", "--to=json", "--citeproc", "--csl=style.csl", "--bibliography=list.json"]
        output = pandoc(exe, folder, options, json.dumps(trial, allow_nan=False).encode("utf-8"))
    return as_document(output), keys
