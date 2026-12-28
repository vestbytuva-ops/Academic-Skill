"""Find an official curriculum starting point offline from explicit school context."""

import argparse
import json
from pathlib import Path
import unicodedata

DIRECTORY = Path(__file__).resolve().parents[1] / "assets/curriculum.json"


def key(label):
    return " ".join(unicodedata.normalize("NFKC", label).casefold().split())


def match(entries, value):
    wanted = key(value)
    for name, entry in entries.items():
        if any(key(label) == wanted for label in [name, *entry.get("aliases", [])]):
            return name, entry
    return None, {}


def lookup(directory, system="", region="", programme=""):
    """Prefer an explicitly named course or board, even when it is unlisted."""
    systems = directory["systems"]
    if key(programme):
        name, entry = match(directory["programmes"], programme)
    elif not key(system):
        return {"status": "clarify", "question": "Which school system or programme is this for?"}
    else:
        name, entry = match(systems, system)
        if key(region):
            name, entry = match(entry.get("regions", {}), region)
        elif not entry:
            # Full names like England can identify a system directly. Short regional
            # codes such as CA have meaning only within a specified parent system.
            matches = [(label, candidate) for country in systems.values()
                       for label, candidate in country.get("regions", {}).items()
                       if key(label) == key(system)]
            if len(matches) == 1:
                name, entry = matches[0]

    if not entry:
        return {
            "status": "unlisted",
            "check": "Find the official syllabus with the named authority, or use the supplied rubric.",
        }
    if "question" in entry:
        return {"status": "clarify", "question": entry["question"]}
    return {
        "status": "starting_point", "name": name,
        "authority": entry["authority"], "url": entry["url"], "check": entry["check"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--system", default="", help="School system, e.g. Norway or Canada")
    parser.add_argument("--region", default="", help="Subdivision within --system, e.g. Ontario")
    parser.add_argument("--programme", default="", help="Programme or exam board, e.g. IB (takes precedence)")
    args = parser.parse_args()
    try:
        directory = json.loads(DIRECTORY.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        parser.error("Cannot read the bundled curriculum directory. Use the official authority directly.")
    print(json.dumps(lookup(directory, **vars(args)), indent=2))


if __name__ == "__main__":
    main()
