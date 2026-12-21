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


# Same short instructions for three output languages. Source text is never translated.
ACTIONS = {
    "selection_pending": ("Fullfør utvalgskontrollen", "Fullfør utvalskontrollen", "Complete the selection checks"),
    "missing_link": ("Mangler rad for studie og rapport", "Manglar rad for studie og rapport",
                     "Missing study and report link"),
    "missing_context": ("Fyll ut feltene", "Fyll ut felta", "Complete the fields"),
    "unclear_result": ("Avklar funnet", "Avklar funnet", "Clarify the finding"),
    "possible_overlap": ("Sjekk overlapp mellom rapporter", "Sjekk overlapp mellom rapportar",
                         "Check for overlap between reports"),
    "repeated_measure": ("Sjekk gjentatt måling", "Sjekk gjenteken måling", "Check for a repeated measurement"),
    "conflicting_counts": ("Avklar ulike tall", "Avklar ulike tal", "Resolve conflicting counts"),
    "count_mismatch": ("Sjekk teller og nevner mot sitatet", "Sjekk teljar og nemnar mot sitatet",
                       "Check the numerator and denominator against the quotation"),
    "finding_number_mismatch": ("Sjekk tallene i funnet", "Sjekk tala i funnet", "Check numbers in the finding"),
    "finding_number_order": ("Sjekk rekkefølgen på tallene", "Sjekk rekkjefølgja på tala", "Check the order of numbers"),
    "finding_quote_mismatch": ("Sjekk ordlyden", "Sjekk ordlyden", "Check the quotation wording"),
    "check_number_format": ("Sjekk tallformatet", "Sjekk talformatet", "Check number formatting"),
    "ledger_review": ("Gå gjennom forskningsloggen", "Gå gjennom forskingsloggen", "Review the research ledger"),
    "missing_claim": ("Oppgi påstands-ID", "Oppgi påstands-ID", "Supply a claim ID"),
    "ambiguous_passage": ("Avklar hvilket tekststed som gjelder", "Avklar kva tekststad som gjeld",
                          "Identify which passage applies"),
    "missing_passage": ("Sjekk påstand, rapport og sted", "Sjekk påstand, rapport og stad",
                        "Check the claim, report and location"),
    "insufficient_evidence": ("Sjekk tilgang, tittel og belegg", "Sjekk tilgang, tittel og belegg",
                              "Check access, title and evidence"),
    "check_source_file": ("Sitatet er ikke bekreftet i en kildefil", "Sitatet er ikkje stadfesta i ei kjeldefil",
                          "Quotation unconfirmed in a source file"),
    "shared_result": ("Sjekk om studiene deler et resultat", "Sjekk om studiane deler eit resultat",
                      "Check whether studies share a result"),
}


def action(issue, language):
    terms = LANGUAGES[language]
    message = ACTIONS[issue["code"]][("nb", "nn", "en").index(language)]
    parts = []
    if "row" in issue:
        parts.append(f"{terms['head'][0]} {issue['row']}")
    if "rows" in issue:
        parts.append(f"{terms['rows']} {', '.join(map(str, issue['rows']))}")
    parts.append(message)
    if "fields" in issue:
        parts.append(", ".join(issue["fields"]))
    if "study_id" in issue:
        parts.append(cell(issue["study_id"], issue["report_id"]))
    if "checks" in issue:
        parts.append(str(issue["checks"]))
    return "- " + " · ".join(parts)


def markdown(rows, summary, language):
    terms = LANGUAGES[language]
    lines = [f"# {terms['title']}", "", f"{terms['scope']} · {terms[summary['scope']]}", "",
             f"**{terms['issues']} · {len(summary['review'])}**", "", terms["note"], ""]
    if summary["review"]:
        lines.extend(action(issue, language) for issue in summary["review"])
        lines.append("")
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
