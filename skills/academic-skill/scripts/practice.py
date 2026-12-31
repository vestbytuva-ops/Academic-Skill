"""Serve one practice prompt at a time from an explicitly supplied, evidence-linked study plan."""
import argparse
import json
from pathlib import Path
import re
import unicodedata

from forskningsdata import KEY, entries, read_json, record, text
from practice_files import LABEL_NAMES, export, write_new
from practice_review import next_question, review
from practice_print import PrintUnavailable
from rens_kildelenker import clean_url


def identifier(value):
    if not isinstance(value, str) or not KEY.fullmatch(value) or len(value) > 64:
        raise ValueError("Use a short, stable ID")
    return value


def plain(value):
    if (not isinstance(value, str) or not value.strip() or len(value) > 8000
            or any(unicodedata.category(c) in ("Cc", "Cs") and c not in "\t\n\r" for c in value)):
        raise ValueError("Expected non-empty study text")
    return value.strip()


def normalized(value):
    return " ".join(unicodedata.normalize("NFC", plain(value)).split()).casefold()


def fields(row, required, optional=()):
    if not set(required) <= set(row) or set(row) - set(required) - set(optional):
        raise ValueError("Check the study fields against the example")


def index(data, name):
    rows, seen = {}, set()
    for item in entries(data, name, "Practice"):
        key = identifier(record(item, name).get("id"))
        if key.casefold() in seen:
            raise ValueError(f"Duplicate {name} ID")
        seen.add(key.casefold())
        rows[key] = item
    if not 1 <= len(rows) <= 500:
        raise ValueError(f"Supply 1 to 500 {name}")
    return rows


def references(row, name, allowed):
    values = entries(row, name, "Practice")
    if any(identifier(k) not in allowed for k in values) or len(values) != len(set(values)):
        raise ValueError(f"Unknown or duplicate {name} reference")
    return values


def validate(data):
    """Validate the links and structure. A reader must verify every answer against the source."""
    fields(record(data, "Practice"), ("format", "id", "title", "language", "sources", "objectives", "items"),
           ("labels",))
    if "labels" in data:
        fields(record(data["labels"], "Labels"), LABEL_NAMES)
        for label in data["labels"].values():
            plain(label)
    if data["format"] != "academic-practice/1":
        raise ValueError("Unknown practice format")
    identifier(data["id"])
    plain(data["title"])
    if not re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*", text(data, "language", "Practice")):
        raise ValueError("Expected a language tag")
    sources = index(data, "sources")
    for source in sources.values():
        fields(source, ("id", "locator", "note"))
        plain(source["locator"])
        plain(source["note"])
    objectives = index(data, "objectives")
    earlier = set()
    for key, goal in objectives.items():
        fields(goal, ("id", "goal", "criterion", "basis", "requires"))
        plain(goal["goal"])
        plain(goal["criterion"])
        if identifier(goal["basis"]) not in sources:
            raise ValueError("Link the criterion to a supplied source or a clearly labelled suggestion")
        # The plan is a teaching sequence. Prerequisites must precede their dependants.
        references(goal, "requires", earlier)
        earlier.add(key)
    tasks = index(data, "items")
    prompts = set()
    for key, item in tasks.items():
        checked = item.get("status") == "checked"
        if not checked and item.get("status") != "unresolved":
            raise ValueError("State whether the key is checked or unresolved")
        required = ("id", "objective", "kind", "evidence", "prompt", "hint", "status")
        fields(item, (*required, "answer", "steps") if checked else (*required, "reason"),
               ("alternatives",) if checked else ())
        if identifier(item["objective"]) not in objectives or item["kind"] not in ("retrieval", "application", "transfer"):
            raise ValueError("Each item needs an existing objective and a practice type")
        if not references(item, "evidence", sources):
            raise ValueError("Link the task to its evidence")
        question = normalized(item["prompt"]).rstrip("?？؟.! ")
        if not question or question in prompts:
            raise ValueError("Empty or duplicate prompt. Clarify the context or merge the acceptable answers.")
        prompts.add(question)
        plain(item["hint"])
        if checked:
            steps = entries(item, "steps", key)
            if not steps:
                raise ValueError("A checked answer needs worked steps")
            for step in steps:
                plain(step)
            answers = [item["answer"], *entries(item, "alternatives", key)]
            if len({normalized(a) for a in answers}) != len(answers):
                raise ValueError("Repeated alternative answer")
        else:
            plain(item["reason"])
    return data


def one(plan, key=None, action="ask"):
    """The default branch returns exactly one prompt. No key, hint, grading or progress write."""
    items = index(plan, "items")
    if key is None:
        key = next(iter(items))
    if key not in items:
        raise ValueError("Choose an existing item ID")
    item = items[key]
    if action == "ask":
        return item["prompt"]
    if action == "hint":
        return item["hint"]
    if action != "answer":
        raise ValueError("Unknown practice action")
    sources = index(plan, "sources")
    reveal = {field: item[field] for field in ("status", "answer", "steps", "alternatives", "reason") if field in item}
    reveal["evidence"] = [clean_url(sources[k]["locator"].strip()) for k in item["evidence"]]
    return json.dumps(reveal, ensure_ascii=False, indent=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("plan", type=Path, help="Local practice plan JSON")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--ask", metavar="ID", help="Print only this prompt (default: first prompt)")
    action.add_argument("--hint", metavar="ID", help="Give the requested hint only")
    action.add_argument("--answer", metavar="ID", help="Reveal this item after an attempt or explicit request")
    action.add_argument("--export", type=Path, metavar="DIR", help="Write questions to a new local folder")
    action.add_argument("--review", type=Path, metavar="LOG", help="Summarise an explicit local attempt file")
    action.add_argument("--next", type=Path, metavar="LOG", help="Choose one eligible question from an attempt file")
    parser.add_argument("--as-of", metavar="YYYY-MM-DD", help="Last date included in the supplied log")
    parser.add_argument("--output", type=Path, metavar="DIR", help="New local directory for the summary and errors")
    parser.add_argument("--spaced", action="store_true", help="Include illustrative next practice dates")
    parser.add_argument("--template", action="store_true", help="Include a blank attempt file for this exact plan")
    parser.add_argument("--key", action="store_true", help="Also write a separate worked answer key")
    parser.add_argument("--cards", action="store_true", help="Include answers in checked Anki and Quizlet cards")
    parser.add_argument("--pdf", action="store_true", help="Add A4 PDFs of selected sheets (requires ReportLab)")
    args = parser.parse_args()
    if (args.key or args.cards or args.pdf or args.template) and not args.export:
        parser.error("--key, --cards, --pdf and --template are only available with --export")
    if args.review:
        if not (args.as_of and args.output):
            parser.error("--review requires --as-of and --output")
    elif args.next:
        if not args.as_of or args.output or args.spaced:
            parser.error("--next needs --as-of and produces no files")
    elif args.as_of is not None or args.output or args.spaced:
        parser.error("Use date options with --review or --next")
    try:
        plan = validate(read_json(args.plan))
        if args.next:
            print(json.dumps(next_question(plan, read_json(args.next), args.as_of), ensure_ascii=True))
            return
        if args.review:
            outputs = review(plan, read_json(args.review), args.as_of, args.spaced)
            write_new(args.output, outputs)
            print(json.dumps({"files": sorted(outputs)}))
            return
        if args.export:
            result = {"files": export(plan, args.export, key=args.key, cards=args.cards,
                                      pdf=args.pdf, template=args.template)}
            if args.cards:
                result["omitted_unresolved"] = sum(row["status"] == "unresolved" for row in plan["items"])
            print(json.dumps(result))
            return
        chosen = "hint" if args.hint is not None else "answer" if args.answer is not None else "ask"
        print(one(plan, getattr(args, chosen), chosen))
    except PrintUnavailable as exc:
        parser.error(str(exc))
    except (OSError, ValueError, TypeError, KeyError, RecursionError, OverflowError):
        if args.review:
            parser.error("Check the plan revision, observations, dates and unused output folder.")
        parser.error("Check the plan, item IDs, evidence, labels and any new output folder.")


if __name__ == "__main__":
    main()
