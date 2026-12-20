"""Collect visible paragraphs from explicitly supplied submission files."""

from dataclasses import dataclass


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


def read_manuscript(path):
    """Locations follow the original line numbers, including intervening blank lines."""
    if path.suffix.lower() != ".txt":
        raise ValueError("Expected a UTF-8 .txt manuscript")
    raw = path.read_text(encoding="utf-8-sig")
    if "\x00" in raw:
        raise ValueError("Unexpected null character in manuscript")
    blocks = tuple(Block(f"L{i}", line.strip()) for i, line in enumerate(raw.splitlines(), 1) if line.strip())
    if not blocks:
        raise ValueError("No readable text in manuscript")
    gaps = tuple(block.location for block in blocks if "\ufffd" in block.text)
    return Manuscript("txt", blocks, gaps)
