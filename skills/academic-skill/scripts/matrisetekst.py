"""Write a descriptive Markdown table per study. Never compute a pooled result."""

import re
from collections import defaultdict
from html import escape

LANGUAGES = {
    "nb": {
        "title": "Litteraturmatrise", "study": "Studie", "rows": "Rader",
        "matrix": "Utvalg og matrise", "structure": "Forskningslogg uten sitater",
        "recorded_quotes": "Sitater i forskningsloggen", "source_files": "Oppgitte kildefiler",
        "scope": "Kontrollgrunnlag", "issues": "Åpne kontrollpunkter",
        "note": "Les tekststedene før du tolker funnene. Samme deltakere kan gå igjen i flere rader.",
        "denominators": "Ulike nevnere over tid", "claim": "Påstand",
        "head": ("Rad", "Rapport og sted", "Utvalg og metode", "Gruppe og tid", "Utfall", "Funn", "Begrensning"),
        "not_measured": "Ikke undersøkt", "not_reported": "Ikke oppgitt i grunnlaget",
        "unclear": "Uklart", "": "Ikke fylt ut",
    },
    "nn": {
        "title": "Litteraturmatrise", "study": "Studie", "rows": "Rader",
        "matrix": "Utval og matrise", "structure": "Forskingslogg utan sitat",
        "recorded_quotes": "Sitat i forskingsloggen", "source_files": "Oppgitte kjeldefiler",
        "scope": "Kontrollgrunnlag", "issues": "Opne kontrollpunkt",
        "note": "Les tekststadene før du tolkar funna. Same deltakarar kan gå att i fleire rader.",
        "denominators": "Ulike nemnarar over tid", "claim": "Påstand",
        "head": ("Rad", "Rapport og stad", "Utval og metode", "Gruppe og tid", "Utfall", "Funn", "Avgrensing"),
        "not_measured": "Ikkje undersøkt", "not_reported": "Ikkje oppgitt i grunnlaget",
        "unclear": "Uklart", "": "Ikkje fylt ut",
    },
    "en": {
        "title": "Literature matrix", "study": "Study", "rows": "Rows",
        "matrix": "Selection and matrix", "structure": "Research ledger without quotes",
        "recorded_quotes": "Recorded quotations", "source_files": "Supplied source files",
        "scope": "Scope", "issues": "Open checks",
        "note": "Read the passages before interpreting results. The same participants may appear in several rows.",
        "denominators": "Different denominators over time", "claim": "Claim",
        "head": ("Row", "Report and location", "Sample and method", "Group and time", "Outcome", "Finding", "Limitation"),
        "not_measured": "Not measured", "not_reported": "Not reported in the material",
        "unclear": "Unclear", "": "Not filled in",
    },
}


def literal(value):
    """Treat cell contents as text even when they contain Markdown or HTML."""
    plain = escape(" ".join(value.split()), quote=False)
    return re.sub(r"([\\|*_\x60{}\[\]()!~$:])", r"\\\1", plain)


def cell(*parts):
    return " · ".join(map(literal, filter(None, parts))) or "—"


def line(values):
    return "| " + " | ".join(values) + " |"


def measurement(row, terms):
    data = row.fields
    claim = f"{terms['claim']} {data['claim_id']}" if data["claim_id"] else ""
    if row.count:
        finding = cell(f"{row.count[0]}/{row.count[1]}", data["finding"])
    elif data["status"] == "text":
        finding = cell(data["finding"])
    else:
        finding = terms[data["status"]]
    return line((str(row.number), cell(row.link[1], data["location"], claim),
                 cell(data["sample"], data["method"]), cell(data["group"], data["timepoint"]),
                 cell(data["outcome"]), finding, cell(data["limitation"])))


def markdown(rows, summary, language):
    terms = LANGUAGES[language]
    lines = [f"# {terms['title']}", "", f"{terms['scope']} · {terms[summary['scope']]}", "",
             f"**{terms['issues']} · {len(summary['review'])}**", "", terms["note"], ""]
    for numbers in summary["different_denominators"]:
        lines.extend([f"{terms['denominators']} · {terms['rows']} {', '.join(map(str, numbers))}", ""])
    studies = defaultdict(list)
    for row in rows:
        studies[row.link[0]].append(row)
    for study, group in studies.items():
        lines.extend([f"## {terms['study']} {literal(study)}", "", line(terms["head"]),
                      line(["---"] * len(terms["head"]))])
        lines.extend(measurement(row, terms) for row in group)
        lines.append("")
    return "\n".join(lines)
