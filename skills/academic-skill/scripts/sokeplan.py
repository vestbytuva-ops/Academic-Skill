"""Draft search strings locally. Nothing is sent, run or counted as a result."""

import argparse
from datetime import date
import json
from pathlib import Path
import re

from forskningsdata import entries, read_json, record, text


def words(item, field, where):
    result = []
    for raw in entries(item, field, where):
        if not isinstance(raw, str) or not raw.strip() or re.search(r'["\r\n]', raw):
            raise ValueError(f"{where}.{field}: use plain terms without quotes or newlines")
        term = " ".join(raw.split())
        if term not in result:
            result.append(term)
    return result


def date_field(item, name, where):
    value = text(item, name, where)
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError(f"{where}.{name}: expected YYYY-MM-DD")
    date.fromisoformat(value)
    return value


def google_filters(filters):
    record(filters, "google")
    if filters.keys() - {"site", "filetype", "after", "before", "exclude"}:
        raise ValueError("Unknown Google filter")
    result = []
    for name in ("site", "filetype"):
        if name in filters:
            value = text(filters, name, "google")
            pattern = r"[a-zA-Z0-9]+" if name == "filetype" else r"(?:[\w-]+\.)+[\w-]+"
            if not re.fullmatch(pattern, value):
                raise ValueError(f"google.{name}: expected a bare domain or file extension")
            result.append(f"{name}:{value}")
    dates = {name: date_field(filters, name, "google") for name in ("after", "before") if name in filters}
    if len(dates) == 2 and dates["after"] >= dates["before"]:
        raise ValueError("google.after must precede google.before")
    result.extend(f"{key}:{value}" for key, value in dates.items())
    result.extend(f'-"{term}"' for term in words(filters, "exclude", "google"))
    return result


def draft(plan):
    record(plan, "Plan")
    text(plan, "question", "Plan")
    if plan.keys() - {"question", "concepts", "google", "challenge", "pubmed"}:
        raise ValueError("Unknown plan field")
    if type(plan.get("pubmed", False)) is not bool:
        raise ValueError("pubmed must be true or false")
    groups = []
    for index, item in enumerate(entries(plan, "concepts", "Plan"), 1):
        where = f"Concept {index}"
        record(item, where)
        terms = words(item, "terms", where)
        headings = words(item, "mesh", where)
        if not terms or item.keys() - {"terms", "mesh"}:
            raise ValueError(f"{where}: supply terms and optional mesh headings")
        if headings and not plan.get("pubmed"):
            raise ValueError("Enable pubmed to use MeSH headings")
        groups.append((terms, headings))
    if not groups:
        raise ValueError("Provide at least one concept")

    queries = []

    def add(platform, purpose, query):
        queries.append({"platform": platform, "purpose": purpose, "query": query, "status": "planned"})

    # Vary one concept at a time so readers can see what a substitution changed.
    first = [terms[0] for terms, _ in groups]
    broad = " ".join(first)
    add("Google Search", "discover", broad)
    for position, (terms, _) in enumerate(groups):
        for term in terms[1:]:
            alternative = first.copy()
            alternative[position] = term
            add("Google Search", "vocabulary", " ".join(alternative))
    focused = " ".join(f'"{term}"' for term in first)
    filters = google_filters(plan.get("google", {}))
    add("Google Search", "focus", " ".join([focused, *filters]))
    for term in words(plan, "challenge", "Plan"):
        add("Google Search", "challenge", f"{broad} {term}")
    add("Google Scholar", "discover", focused)
    if plan.get("pubmed"):
        blocks = []
        for terms, mesh in groups:
            choices = [f'"{term}"[tiab]' for term in terms] + [f'"{term}"[mh]' for term in mesh]
            blocks.append("(" + " OR ".join(choices) + ")")
        add("PubMed", "discover", " AND ".join(blocks))
    return {"scope": "draft_only", "searches": [
        {"id": f"Q{index}", **query} for index, query in enumerate(queries, 1)
    ]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(draft(read_json(args.plan)), indent=2))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
