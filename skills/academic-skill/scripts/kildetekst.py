"""Read local passages chosen by the caller. Never resolve a path in a ledger."""

from pathlib import Path

from forskningsdata import KEY


def pdf_pages(path):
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
    return tuple(pages)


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


def load_sources(bindings, known):
    """Validate every source ID before opening any user-selected file."""
    paths = {}
    for key, filename in bindings:
        if not KEY.fullmatch(key) or key not in known:
            raise ValueError("Unknown source ID in --source")
        if key in paths:
            raise ValueError(f"{key}: supply one file per source ID")
        paths[key] = Path(filename)
    return {key: read_pages(path) for key, path in paths.items()}
