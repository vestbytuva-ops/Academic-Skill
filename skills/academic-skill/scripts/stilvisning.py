"""Render local CSL examples with Pandoc's embedded citeproc, in a temporary directory."""

import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from referansestil import STYLES, sequence
from stildata import prepare

TIMEOUT = 45
LANGUAGES = {"nb": "nb-NO", "nn": "nn-NO", "en": "en-US", "en-GB": "en-GB"}


def find_pandoc():
    executable = shutil.which("pandoc")
    if not executable:
        raise ValueError("Install Pandoc with citeproc for Markdown or previews, or check CSL JSON on its own")
    return str(Path(executable).resolve())


def pandoc(executable, folder, options, content):
    """Never run filters, user-supplied arguments or document commands."""
    try:
        result = subprocess.run(
            [executable, "--sandbox", "--fail-if-warnings", "--data-dir=.", *options],
            input=content, cwd=folder, capture_output=True, timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        raise ValueError("Pandoc took too long. Try a smaller input.") from None
    if result.returncode:
        if "--from=markdown" in options and content:
            raise ValueError("Pandoc could not parse the Markdown cleanly. Check the file and its metadata.")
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


def read_markdown(path):
    """Use the reader only. Never apply the manuscript's metadata to the rendering step."""
    text = path.read_text(encoding="utf-8-sig")
    if "\x00" in text:
        raise ValueError("Expected UTF-8 Markdown without null characters")
    with TemporaryDirectory() as folder:
        result = pandoc(find_pandoc(), folder, ["--from=markdown", "--to=json"], text.encode("utf-8"))
    return as_document(result)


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
    exe = find_pandoc()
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


def visible(nodes):
    """Take formatted inline text only. Link targets and identifiers stay out of the text."""
    parts = []
    for node in nodes:
        kind = node["t"]
        data = node.get("c")
        if kind == "Str":
            parts.append(data)
        elif kind in ("Space", "SoftBreak", "LineBreak"):
            parts.append(" ")
        elif kind in ("Cite", "Span", "Link"):
            parts.append(visible(data[1]))
        elif kind in ("Strong", "Emph", "SmallCaps", "Superscript", "Subscript", "Underline", "Strikeout"):
            parts.append(visible(data))
        elif kind in ("Code", "Math"):
            parts.append(data[1])
        elif kind == "Quoted":
            marks = "“”" if data[0]["t"] == "DoubleQuote" else "‘’"
            parts.append(marks[0] + visible(data[1]) + marks[1])
        else:
            raise ValueError("Unsupported citation output. Inspect the reference manually.")
    return "".join(parts)


def summarize(output, reverse, report):
    """Preserve the actual sort order and align each formatted group with its source."""
    groups = report["sequence"]["groups"]
    blocks = output["blocks"]
    if len(blocks) != len(groups) + 1 or blocks[-1]["t"] != "Div" or blocks[-1]["c"][0][0] != "refs":
        raise ValueError("Expected one rendered paragraph per group and a bibliography")
    citations = []
    for paragraph, group in zip(blocks[:-1], groups, strict=True):
        if paragraph["t"] != "Para":
            raise ValueError("Unexpected citation paragraph")
        text = visible(paragraph["c"]).strip()
        if not text:
            raise ValueError("Empty citation in preview")
        citations.append({"location": group["location"], "ids": group["ids"], "text": text})
    bibliography = []
    seen = set()
    for entry in blocks[-1]["c"][1]:
        key = entry["c"][0][0].removeprefix("ref-") if entry["t"] == "Div" else ""
        if key not in reverse or key in seen:
            raise ValueError("Unexpected key in rendered bibliography")
        body = " ".join(visible(p["c"]) for p in entry["c"][1] if p["t"] in ("Para", "Plain")).strip()
        if not body:
            raise ValueError("Empty bibliography entry")
        bibliography.append({"id": reverse[key], "text": body})
        seen.add(key)
    if seen != reverse.keys():
        raise ValueError("Incomplete rendered bibliography")
    return {"citations": citations, "bibliography": bibliography}


def add_preview(items, document, report, language):
    """Keep the diagnostic report intact when no unambiguous preview can be made."""
    citations = report["sequence"]
    if citations["basis"] == "unresolved" or not citations["groups"]:
        report["review"].append("Resolve the citation keys and coverage before requesting a preview")
        return None
    locale = LANGUAGES[language]
    output, reverse = render(items, document, report, locale)
    preview = summarize(output, reverse, report)
    preview["locale"] = locale
    if report["style"]["key"] == "vancouver":
        for n, (_, group) in enumerate(sequence(items, document), 1):
            if any(cite.get("citationSuffix") for cite in group):
                report["review"].append(f"Group {n}: check locator manually, Vancouver can omit citation suffixes")
    report["preview"] = preview
    return output
