"""Read local passages chosen by the caller. Never resolve a path in a ledger."""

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


def normalized(text):
    """Fold layout artifacts only. Keep case, accents, punctuation and hard hyphens."""
    text = unicodedata.normalize("NFC", text).translate(LIGATURES)
    text = re.sub(r"(?<=[^\W\d_])\u00ad\s*(?=[^\W\d_])", "", text)
    return " ".join(text.split())


def quote_pattern(quote):
    """Do not find a word inside another word or a value inside a larger number."""
    left = r"(?<!\w)" if quote[0].isalnum() else ""
    right = r"(?!\w)" if quote[-1].isalnum() else ""
    if quote[0].isdigit():
        left += r"(?<![.,+\-−])(?<![+\-−] )"
        if re.match(r"\d{3}(?!\d)", quote):
            left += r"(?<!\d )"
    if quote[-1].isdigit():
        right += r"(?![.,]\d| \d{3}(?!\d))"
    return re.compile(left + re.escape(quote) + right)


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


class Document:
    """Normalize each physical page once per document, never across page breaks."""

    def __init__(self, pages):
        self.pages = pages
        self.searchable = tuple(normalized(page) for page in pages)
        self.gaps = [i for i, page in enumerate(self.pages, 1) if text_layer_warnings(page)]

    def locate(self, quote, page_number=None, lines=None):
        if page_number is not None and (type(page_number) is not int or page_number < 1):
            raise ValueError("Expected a positive physical page number")
        needle = normalized(quote)
        if not needle:
            raise ValueError("Expected a non-empty quote")
        if lines is not None:
            if (page_number is None or not isinstance(lines, (list, tuple)) or len(lines) != 2
                    or any(type(line) is not int for line in lines)):
                raise ValueError("lines require a physical page and two integer endpoints")
            start, end = lines
            if start < 1 or end < start:
                raise ValueError("Invalid lines range")
            full = self.locate(quote, page_number)
            full["lines"] = [start, end]
            if full["status"] in ("out_of_range", "incomplete_text") or page_number in self.gaps:
                return full
            page_lines = self.pages[page_number - 1].split("\n")
            if not page_lines[-1]:
                page_lines.pop()
            if end > len(page_lines):
                raise ValueError("Line range extends beyond the source page")
            selected = "\n".join(page_lines[start - 1:end])
            subset = Document((selected,)).locate(quote)
            if subset["occurrences"] and full["occurrences"]:
                if "line" in subset:
                    subset["line"] += start - 1
                return {**subset, "pages": [page_number], "requested_page": page_number,
                        "lines": [start, end], "unreadable_pages": self.gaps}
            if full["occurrences"]:
                full["status"] = "wrong_lines"
            return full
        # A lookahead also counts overlapping matches, e.g. "go go" in "go go go".
        pattern = re.compile("(?=" + quote_pattern(needle).pattern + ")")
        matches = {}
        for i, page in enumerate(self.searchable, 1):
            if needle not in page:
                continue
            hits = sum(1 for _ in pattern.finditer(page))
            if hits:
                matches[i] = hits
        selected = matches
        if page_number is not None:
            selected = {i: n for i, n in matches.items() if i == page_number}
        count = sum(selected.values())
        result = {"pages": list(selected), "occurrences": count, "unreadable_pages": self.gaps}
        if page_number is not None:
            result["requested_page"] = page_number
        if page_number is not None and page_number > len(self.pages):
            status = "out_of_range"
        elif not count:
            incomplete = bool(self.gaps) if page_number is None else page_number in self.gaps
            status = "incomplete_text" if incomplete else "not_found"
            if matches:
                result["other_pages"] = list(matches)
                if not incomplete:
                    status = "wrong_page"
        elif count > 1:
            status = "ambiguous"
        elif next(iter(selected)) in self.gaps:
            status = "incomplete_text"
        else:
            index = next(iter(selected)) - 1
            literal = quote_pattern(quote).search(self.pages[index])
            status = "exact" if literal else "normalized"
            if literal:
                result["line"] = self.pages[index].count("\n", 0, literal.start()) + 1
        return {"status": status, **result}
