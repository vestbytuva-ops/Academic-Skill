"""Compare literal expression counts in two local UTF-8 texts without printing their content.

Usage: python sjekk_uttrykk.py original.txt revision.txt expressions.json [--text en|nb]

The JSON file is a list of strings copied exactly from the original. Exit codes:
0: counts match; 1: a count changed; 2: invalid input or expression absent in original.
Only zero-based list indices and counts are printed, never the text or file paths.
"""

import json
import re
import sys
from pathlib import Path


def tell_forekomster(tekst, uttrykk):
    """Count overlapping literal matches, excluding fragments of adjacent numbers."""
    venstre = r"(?<!\d)(?<!\d[.,])" if uttrykk[0].isdecimal() else ""
    hoyre = r"(?!\d|[.,]\d)" if uttrykk[-1].isdecimal() else ""
    moenster = re.compile(venstre + re.escape(uttrykk) + hoyre)
    antall = 0
    treff = moenster.search(tekst)
    while treff:
        antall += 1
        treff = moenster.search(tekst, treff.start() + 1)
    return antall


def sjekk_uttrykk(original, revisjon, uttrykk_liste, language="en"):
    """Return the exit code and sanitized report lines for the selected locale."""
    if language not in ("en", "nb"):
        raise ValueError("Choose en or nb for diagnostics")
    error, passed = ("ERROR", "PASS") if language == "en" else ("FEIL", "BESTÅTT")
    index = "index" if language == "en" else "indeks"
    original_count = "original_count" if language == "en" else "antall_original"
    revised_count = "revised_count" if language == "en" else "antall_revisjon"
    if not isinstance(original, str) or not isinstance(revisjon, str):
        return 2, [error]
    if not isinstance(uttrykk_liste, list) or not uttrykk_liste:
        return 2, [error]

    avvik = []
    for indeks, uttrykk in enumerate(uttrykk_liste):
        if not isinstance(uttrykk, str) or not uttrykk:
            return 2, [f"{error} {index}={indeks}"]
        antall_original = tell_forekomster(original, uttrykk)
        if antall_original == 0:
            return 2, [f"{error} {index}={indeks} {original_count}=0"]
        antall_revisjon = tell_forekomster(revisjon, uttrykk)
        if antall_revisjon != antall_original:
            avvik.append(
                f"{error} {index}={indeks} {original_count}={antall_original} "
                f"{revised_count}={antall_revisjon}"
            )
    if avvik:
        return 1, avvik
    return 0, [passed]


def les_utf8(sti):
    # Reading bytes preserves CR, LF and CRLF in quoted text.
    return Path(sti).read_bytes().decode("utf-8-sig")


def hovedprogram(argumenter):
    """Read three local files and emit count-only diagnostics."""
    if argumenter == ["--help"]:
        print(__doc__)
        return 0
    language = "en"
    if "--text" in argumenter:
        position = argumenter.index("--text")
        if position != len(argumenter) - 2 or argumenter[-1] not in ("en", "nb"):
            print("ERROR")
            return 2
        language = argumenter[-1]
        argumenter = argumenter[:-2]
    error = "ERROR" if language == "en" else "FEIL"
    if len(argumenter) != 3:
        print(error)
        return 2
    try:
        original = les_utf8(argumenter[0])
        revisjon = les_utf8(argumenter[1])
        uttrykk_liste = json.loads(les_utf8(argumenter[2]))
    except (OSError, ValueError, RecursionError):
        print(error)
        return 2
    status, linjer = sjekk_uttrykk(original, revisjon, uttrykk_liste, language)
    for linje in linjer:
        print(linje)
    return status


if __name__ == "__main__":
    sys.exit(hovedprogram(sys.argv[1:]))
