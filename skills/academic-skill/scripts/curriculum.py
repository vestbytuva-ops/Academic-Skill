"""Find an official curriculum starting point offline from explicit school context."""

import argparse
from datetime import date
import json
from pathlib import Path
import unicodedata

DIRECTORY = Path(__file__).resolve().parents[1] / "assets/curriculum.json"
NORWAY = DIRECTORY.with_name("udir.json")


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
    if key(programme) == "lk20":
        name, entry = match(systems, "Norway")
    elif key(programme) or key(system) == "lk20s":
        name, entry = match(directory["programmes"], programme if key(programme) else system)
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


def subject_route(portal, subject="", stage="", on_date=""):
    """Resolve a candidate section only after the governing programme has been chosen."""
    if portal.get("name") != "Norway" or not any((subject, stage, on_date)):
        return portal
    if not key(subject) or not on_date:
        return {**portal, "status": "clarify",
                "question": "Which subject and assignment date determine the applicable plan?"}
    if date.fromisoformat(on_date).isoformat() != on_date:
        raise ValueError("Expected YYYY-MM-DD")
    data = json.loads(NORWAY.read_text(encoding="utf-8"))
    selected = [p for p in data["plans"] if key(subject) in (p["subject"], key(p["code"]))
                and p["from"] <= on_date and (p["through"] is None or on_date <= p["through"])]
    if len(selected) != 1:
        return {**portal, "status": "verify_version", "checked": data["checked"],
                "check": "Find the applicable course and date in the official directory before choosing an aim."}
    course = selected[0]
    root = data["url"] + course["code"].lower()
    result = {**portal, "code": course["code"], "checked": data["checked"],
              "validity": root + "/gyldighet-og-innfoering",
              "core_elements": root + "/om-faget/kjerneelementer",
              "basic_skills": root + "/om-faget/grunnleggende-ferdigheter"}
    level = key(stage).removesuffix(". trinn").replace(" ", "-")
    if level not in course["stages"]:
        return {**result, "status": "clarify", "stages": list(course["stages"]),
                "question": "Which assessment stage and pathway apply to this assignment?"}
    url = root + "/kompetansemaal-og-vurdering/" + course["stages"][level]
    return {**result, "status": "candidate", "stage": level, "url": url,
            "check": "Open the validity and assessment pages. This offline directory supplies no verified aim."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--system", default="", help="School system, e.g. Norway or Canada")
    parser.add_argument("--region", default="", help="Subdivision within --system, e.g. Ontario")
    parser.add_argument("--programme", default="", help="Programme or exam board, e.g. IB (takes precedence)")
    parser.add_argument("--subject", default="", help="Norwegian subject name or curriculum code")
    parser.add_argument("--stage", default="", help="Assessment endpoint such as 10, vg3-sf, vg3-pb or it2")
    parser.add_argument("--date", default="", help="Assignment date in YYYY-MM-DD form")
    args = parser.parse_args()
    try:
        directory = json.loads(DIRECTORY.read_text(encoding="utf-8"))
        portal = lookup(directory, args.system, args.region, args.programme)
        result = subject_route(portal, args.subject, args.stage, args.date)
    except (OSError, ValueError):
        parser.error("Check the date and curriculum directory, or use the official authority directly.")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
