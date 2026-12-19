"""Read local passages chosen by the caller. Never resolve a path in a ledger."""

from pathlib import Path

from forskningsdata import KEY


def read_pages(path):
    """Return physical pages, including any with no usable text."""
    if path.suffix.lower() not in (".txt", ".md"):
        raise ValueError("Choose a UTF-8 .txt or .md source")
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
