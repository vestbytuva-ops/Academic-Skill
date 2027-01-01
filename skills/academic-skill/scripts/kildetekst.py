"""Read local passages chosen by the caller. Never resolve a path in a ledger."""

from bisect import bisect_left
import re
import unicodedata
from pathlib import Path

from forskningsdata import KEY


def pdf_content(path, *, anonymous=False):
    """Keep PDF positions one-based in reports, even for blank or image-only pages."""
    try:
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
    except ImportError:
        raise ValueError("PDF input requires pypdf. Alternatively supply a UTF-8 text export.") from None
    with path.open("rb") as stream:
        try:
            reader = PdfReader(stream)
            if reader.is_encrypted:
                raise ValueError("Encrypted PDF. Use an authorized, readable copy.")
            identity = ()
            if anonymous and reader.metadata and str(reader.metadata.get("/Author") or "").strip():
                identity = ("pdf_author",)
            pages = []
            for page in reader.pages:
                try:
                    pages.append(page.extract_text() or "")
                except (PyPdfError, ValueError, KeyError, IndexError, TypeError):
                    # A damaged page is a coverage gap, not an absent quotation.
                    pages.append("")
        except (PyPdfError, KeyError, IndexError, TypeError) as exc:
            raise ValueError("Could not read the PDF page structure") from exc
    if not pages:
        raise ValueError("The PDF has no pages")
    return tuple(pages), identity


def pdf_pages(path):
    return pdf_content(path)[0]


def read_pages(path):
    """Return physical pages, including any with no usable text."""
    if path.suffix.lower() == ".pdf":
        return pdf_pages(path)
    if path.suffix.lower() not in (".txt", ".md"):
        raise ValueError("Choose a PDF or a UTF-8 .txt or .md source")
    content = path.read_text(encoding="utf-8-sig")
    if "\x00" in content:
        raise ValueError("Expected UTF-8 text, found a null character")
    return tuple(content.split("\f"))


def source_paths(bindings, known):
    """Validate every source ID before opening any user-selected file."""
    paths = {}
    for key, filename in bindings:
        if not KEY.fullmatch(key) or key not in known:
            raise ValueError("Unknown source ID in --source")
        if key in paths:
            raise ValueError(f"{key}: supply one file per source ID")
        paths[key] = Path(filename)
    return paths


def load_sources(bindings, known):
    return {key: read_pages(path) for key, path in source_paths(bindings, known).items()}


LIGATURES = str.maketrans({"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl"})


SOFT_WRAP = re.compile(r"(?<=[^\W\d_])\u00ad\s*(?=[^\W\d_])")


def fold_layout(text, *, keep_lines=False):
    """Apply the same character transformations for searching and physical offsets."""
    text = unicodedata.normalize("NFC", text).translate(LIGATURES)
    if keep_lines:
        return SOFT_WRAP.sub(lambda match: match.group()[1:], text)
    return SOFT_WRAP.sub("", text)


def normalized(text):
    """Fold layout artifacts only. Keep case, accents, punctuation and hard hyphens."""
    return " ".join(fold_layout(text).split())


def searchable_page(text, suffix, numbered_speaker_labels):
    """Separate declared structural labels after joining soft-wrapped words."""
    text = fold_layout(text)
    patterns = []
    if numbered_speaker_labels and suffix in (".txt", ".md"):
        patterns.append(r"[ \t]*(?:(?:participant|speaker|interviewer|respondent)[ \t]+|P)\d+[ \t]*")
    if suffix == ".md":
        patterns.append(r" {0,3}#{1,6}[ \t]+[^\n]*")
    if not patterns:
        return " ".join(text.split())
    labels = "|".join(patterns)
    blocks = re.split(rf"^({labels})$", text, flags=re.MULTILINE | re.IGNORECASE)
    return "\n".join(" ".join(block.split()) for block in blocks if block.strip())


def quote_pattern(quote, *, paragraphs=False):
    """Do not find a word inside another word or a value inside a larger number."""
    left = r"(?<!\w)" if quote[0].isalnum() else ""
    right = r"(?!\w)" if quote[-1].isalnum() else ""
    if quote[0].isdigit():
        left += r"(?<![.,+\-−])(?<![+\-−] )"
        if re.match(r"\d{3}(?!\d)", quote):
            left += r"(?<!\d )"
    if quote[-1].isdigit():
        right += r"(?![.,]\d| \d{3}(?!\d))"
    body = re.escape(quote)
    if paragraphs:
        body = body.replace(r"\ ", r"[ \n]")
    return re.compile(left + body + right)


# In a single-quoted passage an apostrophe between letters is part of the text.
QUOTED = re.compile(
    r'«([^«»]+)»|“([^“”]+)”|”([^”]+)”|"([^"]+)"'
    r"|‘((?:[^’]|(?<=\w)’(?=\w))+)’(?!\w)"
    r"|(?<!\w)'((?:[^']|(?<=\w)'(?=\w))+)'(?!\w)"
)


def direct_quotes(statement, passages):
    """Locate each marked quotation inside a single supporting passage."""
    failures = []
    excerpts = [m.group(m.lastindex) for m in QUOTED.finditer(statement)]
    for index, excerpt in enumerate(excerpts, 1):
        needle = normalized(excerpt)
        if not needle or not any(quote_pattern(needle).search(normalized(p)) for p in passages):
            failures.append(index)
    return {"checked": len(excerpts), "unmatched": failures}


# These are cues to re-read the sentence, never a verdict on entailment.
NEGATION = re.compile(r"\b(?:ikke|ikkje|ingen|aldri|uten|utan|not|no|none|never|without)\b|n['’]t\b", re.I)
STRONGER = {
    "universal": re.compile(r"\b(?:alle|samtlige|all|every|everyone|always|alltid)\b", re.I),
    "causal": re.compile(r"\b(?:forårsake[rt]|førte til|fører til|causes?|caused|led to)\b", re.I),
    "certainty": re.compile(r"\b(?:beviser|beviste|bevist|proves?|proved|proven|guarantees?)\b", re.I),
}


def wording_cues(statement, passages):
    """Flag selected changes of force in short passages in Norwegian or English."""
    cues = []
    if len(passages) == 1 and bool(NEGATION.search(statement)) != bool(NEGATION.search(passages[0])):
        cues.append("negation")
    for label, pattern in STRONGER.items():
        if pattern.search(statement) and not any(pattern.search(p) for p in passages):
            cues.append(label)
    return cues


def text_layer_warnings(raw):
    """Conservative extraction signals, independent of language and page length."""
    if not raw.strip():
        return ["no_text"]
    warnings = []
    if "\ufffd" in raw:
        warnings.append("replacement_character")
    if any(unicodedata.category(c) in ("Cs", "Co") or
           unicodedata.category(c) == "Cc" and not c.isspace() for c in raw):
        warnings.append("unmapped_characters")
    if re.search(r"\(cid:\d+\)", raw, re.IGNORECASE):
        warnings.append("missing_glyph_map")
    if not any(c.isprintable() and not c.isspace() for c in raw):
        warnings.append("invisible_text")
    return warnings


def validate_lines(lines, page_number):
    if (page_number is None or not isinstance(lines, (list, tuple)) or len(lines) != 2
            or any(type(line) is not int for line in lines) or not 1 <= lines[0] <= lines[1]):
        raise ValueError("lines require a physical page and two ordered positive integers")


def page_hits(raw, searchable, pattern, needle, quote, lines):
    """Filter full-page matches in a common coordinate system without layout whitespace."""
    rows = fold_layout(raw, keep_lines=True).split("\n")
    if not rows[-1]:
        rows.pop()
    if lines and lines[1] > len(rows):
        raise ValueError("Line range extends beyond the source page")
    ends = []
    offset = 0
    for row in rows:
        offset += len("".join(row.split()))
        ends.append(offset)

    spaces = [i for i, char in enumerate(searchable) if char.isspace()]
    width = len(needle.replace(" ", ""))
    hits = []
    for match in pattern.finditer(searchable):
        start = match.start() - bisect_left(spaces, match.start())
        first = bisect_left(ends, start + 1) + 1
        last = bisect_left(ends, start + width) + 1
        hits.append((start, first, last))
    selected = [hit for hit in hits if not lines or lines[0] <= hit[1] and hit[2] <= lines[1]]
    candidates = selected or hits
    literal_line = None
    if len(candidates) == 1:
        offset, first, _ = candidates[0]
        # A literal elsewhere (e.g. inside a wrapped number) cannot upgrade this hit.
        for literal in quote_pattern(quote).finditer(raw):
            if raw.count("\n", 0, literal.start()) + 1 != first:
                continue
            prefix = normalized(raw[:literal.start()])
            if len(prefix.replace(" ", "")) == offset:
                literal_line = first
                break
    return len(hits), len(selected), literal_line


class Document:
    """Normalize each physical page once per document, never across page breaks."""

    def __init__(self, pages, *, suffix=None, numbered_speaker_labels=False):
        self.pages = pages
        self.searchable = tuple(searchable_page(page, suffix, numbered_speaker_labels) for page in pages)
        self.gaps = [i for i, page in enumerate(self.pages, 1) if text_layer_warnings(page)]

    def locate(self, quote, page_number=None, lines=None):
        if page_number is not None and (type(page_number) is not int or page_number < 1):
            raise ValueError("Expected a positive physical page number")
        needle = normalized(quote)
        if not needle:
            raise ValueError("Expected a non-empty quote")
        if lines is not None:
            validate_lines(lines, page_number)
        # A lookahead also counts overlapping matches, e.g. "go go" in "go go go".
        pattern = re.compile("(?=" + quote_pattern(needle, paragraphs=True).pattern + ")")
        matches = {}
        wrong_lines = False
        literal_line = None
        for i, page in enumerate(self.searchable, 1):
            if i == page_number and lines and i not in self.gaps:
                hits, contained, literal_line = page_hits(self.pages[i - 1], page, pattern, needle, quote, lines)
                wrong_lines = bool(hits and not contained)
                hits = contained or hits
            elif needle in page.replace("\n", " "):
                hits = sum(1 for _ in pattern.finditer(page))
            else:
                continue
            if hits:
                matches[i] = hits
        selected = matches
        if page_number is not None:
            selected = {i: n for i, n in matches.items() if i == page_number}
        count = sum(selected.values())
        result = {"pages": list(selected), "occurrences": count, "unreadable_pages": self.gaps}
        if page_number is not None:
            result["requested_page"] = page_number
        if lines:
            result["lines"] = list(lines)
        if page_number is not None and page_number > len(self.pages):
            status = "out_of_range"
        elif not count:
            incomplete = bool(self.gaps) if page_number is None else page_number in self.gaps
            status = "incomplete_text" if incomplete else "not_found"
            if matches:
                result["other_pages"] = list(matches)
                if not incomplete:
                    status = "wrong_page"
        elif wrong_lines:
            status = "wrong_lines"
            if literal_line:
                result["line"] = literal_line
        elif count > 1:
            status = "ambiguous"
        elif next(iter(selected)) in self.gaps:
            status = "incomplete_text"
        else:
            index = next(iter(selected)) - 1
            if not lines:
                _, _, literal_line = page_hits(self.pages[index], self.searchable[index], pattern, needle, quote, None)
            status = "exact" if literal_line else "normalized"
            if literal_line:
                result["line"] = literal_line
        return {"status": status, **result}
