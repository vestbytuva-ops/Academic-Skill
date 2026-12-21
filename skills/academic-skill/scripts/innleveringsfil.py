"""Collect visible paragraphs from explicitly supplied submission files."""

import re
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Block:
    location: str
    text: str
    level: int = 0
    table: bool = False


@dataclass(frozen=True)
class Manuscript:
    format: str
    blocks: tuple[Block, ...]
    gaps: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()
    identity: tuple[str, ...] = ()
    metadata_locations: tuple[str, ...] = ()
    identity_markers: tuple[tuple[str, str], ...] = ()


HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+?)\s*$")
FENCE = re.compile(r"^ {0,3}(\x60{3,}|~{3,})")
DIVIDER = re.compile(r"^\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?$")
FIELD = re.compile(r"""^["']?[\w.-]+["']?:(?:\s|$)""")
IDENTITY_FIELD = re.compile(
    r"""^(?:-\s+)?["']?(?:authors?|creator|forfatt(?:er|ar)(?:e|ar)?|e-?mail|orcid|affiliation)["']?:(?:\s|$)""",
    re.I,
)


def front_matter_end(lines):
    """Recognize a simple leading mapping without treating two horizontal rules as metadata."""
    if not lines or lines[0].rstrip() != "---":
        return 0
    found = False
    for n, line in enumerate(lines[1:], 2):
        if line.rstrip() in ("---", "..."):
            return n if found else 0
        if not found and line.strip() and not line.lstrip().startswith("#"):
            if not FIELD.match(line):
                return 0
            found = True
    return None if found else 0


def markdown(lines):
    """Keep common prose and headings, excluding fenced examples and front matter."""
    blocks, gaps = [], []
    fence = None
    last_line = 0
    table = False
    start = front_matter_end(lines)
    if start is None:
        gaps.append("L1")
        start = 0
    for n, line in enumerate(lines[start:], start + 1):
        value = line.strip()
        if fence:
            if re.fullmatch(re.escape(fence[0]) + "{" + str(len(fence)) + ",}", value):
                fence = None
            continue
        opening = FENCE.match(line)
        if opening:
            fence = opening[1]
            opened_at = n
            table = False
            continue
        if not value:
            table = False
            continue
        previous = n == last_line + 1 and blocks and not blocks[-1].level
        if previous and re.fullmatch(r"=+|-+", value) and not table:
            blocks[-1] = replace(blocks[-1], level=1 if value.startswith("=") else 2)
            continue
        if previous and "|" in blocks[-1].text and DIVIDER.fullmatch(value):
            blocks[-1] = replace(blocks[-1], table=True)
            table = True
            continue
        table = table and "|" in value
        heading = HEADING.fullmatch(line)
        level = len(heading[1]) if heading else 0
        if heading:
            value = re.sub(r"\s+#+$", "", heading[2])
        value = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", value)
        if value.strip():
            blocks.append(Block(f"L{n}", value, level, table))
            last_line = n
    if fence:
        gaps.append(f"L{opened_at}")
    return blocks, gaps


def pdf_manuscript(path, anonymous):
    """Number extracted lines within each physical page. No OCR or heading inference."""
    from kildetekst import pdf_content

    pages, identity = pdf_content(path, anonymous=anonymous)
    blocks, gaps = [], []
    for i, page in enumerate(pages, 1):
        if not page.strip() or "\ufffd" in page:
            gaps.append(f"PDF{i}")
        for n, line in enumerate(page.splitlines(), 1):
            if line.strip():
                blocks.append(Block(f"PDF{i}-L{n}", line.strip()))
    return Manuscript("pdf", tuple(blocks), tuple(gaps), identity=identity)


def read_manuscript(path, *, anonymous=False):
    """Locations follow the original line numbers, including intervening blank lines."""
    extension = path.suffix.lower()
    if extension == ".pdf":
        return pdf_manuscript(path, anonymous)
    if extension == ".docx":
        from wordkontroll import read_word

        return read_word(path, anonymous=anonymous)
    if extension not in (".txt", ".md"):
        raise ValueError("Expected .pdf, .docx or a UTF-8 .txt or .md manuscript")
    raw = path.read_text(encoding="utf-8-sig")
    if "\x00" in raw:
        raise ValueError("Unexpected null character in manuscript")
    lines = raw.splitlines()
    locations = ()
    if extension == ".md":
        blocks, gaps = markdown(lines)
        if anonymous:
            end = front_matter_end(lines)
            locations = tuple(f"L{n}" for n, row in enumerate(lines[1:end], 2)
                              if IDENTITY_FIELD.match(row.lstrip()))
    else:
        blocks = [Block(f"L{i}", line.strip()) for i, line in enumerate(lines, 1) if line.strip()]
        gaps = []
    if not blocks:
        raise ValueError("No readable text in manuscript")
    gaps.extend(block.location for block in blocks if "\ufffd" in block.text)
    return Manuscript(extension[1:], tuple(blocks), tuple(gaps), metadata_locations=locations)
