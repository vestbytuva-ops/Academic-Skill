"""Read WordprocessingML locally without extracting files or following relationships."""

import re
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

from innleveringsfil import Block, Manuscript
from manuskontroll import IDENTIFIERS

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MAX_XML = 16 * 1024 * 1024
SUPPLEMENT = re.compile(r"word/(header[0-9]*|footer[0-9]*|footnotes|endnotes)\.xml")


def part(package, name):
    if package.getinfo(name).file_size > MAX_XML:
        raise ValueError("Word XML part exceeds 16 MiB. Use a text export.")
    raw = package.read(name)
    if b"<!DOCTYPE" in raw or b"\x00" in raw:
        raise ValueError("Unsupported Word XML. Use a text export.")
    return ET.fromstring(raw)


def outline(properties):
    if properties is not None:
        level = properties.find(W + "outlineLvl")
        if level is not None:
            value = level.get(W + "val", "")
            if value in "012345678" and len(value) == 1:
                return int(value) + 1
            return 0
    return None


def heading_styles(package):
    levels = {}
    if "word/styles.xml" in package.namelist():
        for style in part(package, "word/styles.xml").iter(W + "style"):
            level = outline(style.find(W + "pPr"))
            key = style.get(W + "styleId")
            if key and level is not None:
                levels[key] = level
    return levels


def heading_level(paragraph, levels):
    level = outline(paragraph.find(W + "pPr"))
    if level is not None:
        return level
    style = paragraph.find(f"{W}pPr/{W}pStyle")
    if style is None:
        return 0
    key = style.get(W + "val", "")
    if key in levels:
        return levels[key]
    match = re.fullmatch(r"(?:Heading|Overskrift)\s*([1-9])", key, re.I)
    return int(match[1]) if match else 0


def paragraphs(element, table=False):
    for child in element:
        if child.tag == W + "p":
            yield child, table
        elif child.tag not in (W + "del", W + "moveFrom"):
            yield from paragraphs(child, table or child.tag == W + "tbl")


def enabled(node):
    return node is not None and node.get(W + "val", "1").lower() not in ("off", "0", "false")


def paragraph_text(node):
    if node.tag == W + "r" and enabled(node.find(f"{W}rPr/{W}vanish")):
        return ""
    if node.tag == W + "t":
        return node.text or ""
    if node.tag in (W + "tab", W + "br", W + "cr"):
        return " "
    if node.tag in (W + "del", W + "moveFrom", W + "txbxContent"):
        return ""
    return "".join(paragraph_text(child) for child in node)


def editorial_signals(body, names):
    """Report editing traces without reading comment bodies or accepting changes."""
    tags = {node.tag for node in body.iter()}
    notes = []
    if "word/comments.xml" in names or W + "commentReference" in tags:
        notes.append("word_comments")
    revisions = ("ins", "del", "moveFrom", "moveTo", "rPrChange", "pPrChange", "tblPrChange")
    if any(W + name in tags for name in revisions):
        notes.append("word_revisions")
    if any(enabled(node) for node in body.iter(W + "vanish")):
        notes.append("word_hidden")
    if any(node.get(W + "dirty", "").lower() in ("on", "1", "true")
           for node in body.iter() if node.tag in (W + "fldChar", W + "fldSimple")):
        notes.append("word_stale_field")
    if any(W + name in tags for name in ("footnoteReference", "endnoteReference", "txbxContent", "altChunk")):
        notes.append("word_outside_body")
    return tuple(notes)


def property_flags(package):
    if "docProps/core.xml" not in package.namelist():
        return ()
    root = part(package, "docProps/core.xml")
    fields = {"creator": "word_author", "lastModifiedBy": "word_editor"}
    found = {node.tag.rsplit("}", 1)[-1] for node in root if (node.text or "").strip()}
    return tuple(code for name, code in fields.items() if name in found)


def supplementary_markers(package):
    """Keep only marker types and paragraph locations outside the document body."""
    hits = []
    remaining = MAX_XML
    for info in sorted(package.infolist(), key=lambda item: item.filename):
        match = SUPPLEMENT.fullmatch(info.filename)
        if not match:
            continue
        remaining -= info.file_size
        if remaining < 0:
            raise ValueError("Word headers, footers and notes exceed 16 MiB. Inspect them separately.")
        root = part(package, info.filename)
        for n, (paragraph, _) in enumerate(paragraphs(root), 1):
            value = paragraph_text(paragraph)
            for kind, pattern in IDENTIFIERS.items():
                if pattern.search(value):
                    hits.append((kind, f"{match[1]}-P{n}"))
    return tuple(hits)


def read_word(path, *, anonymous=False):
    try:
        with ZipFile(path) as package:
            names = package.namelist()
            if len(names) != len(set(names)) or "word/document.xml" not in names:
                raise ValueError("Expected an unambiguous DOCX document")
            body = part(package, "word/document.xml").find(W + "body")
            if body is None:
                raise ValueError("Unsupported DOCX body. Use a text export.")
            levels = heading_styles(package)
            notes = editorial_signals(body, names)
            identity = property_flags(package) if anonymous else ()
            markers = supplementary_markers(package) if anonymous else ()
            blocks = []
            for i, (p, table) in enumerate(paragraphs(body), 1):
                value = paragraph_text(p).strip()
                if value:
                    blocks.append(Block(f"P{i}", value, 0 if table else heading_level(p, levels), table))
    except (BadZipFile, ET.ParseError, RuntimeError, RecursionError) as exc:
        raise ValueError("Could not read DOCX. Use a readable copy or a text export.") from exc
    if not blocks:
        raise ValueError("No readable paragraphs in DOCX body")
    gaps = tuple(block.location for block in blocks if "\ufffd" in block.text)
    return Manuscript("docx", tuple(blocks), gaps, notes, identity, identity_markers=markers)
