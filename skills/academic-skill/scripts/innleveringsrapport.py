"""Short Norwegian and English review notes, with locations instead of private values."""

MESSAGES = {
    "word_comments": ("Se gjennom kommentarene i Word.", "Review the Word comments."),
    "word_revisions": ("Ta stilling til sporede endringer.", "Review the tracked changes."),
    "word_hidden": ("Kontroller skjult tekst.", "Inspect hidden text."),
    "word_stale_field": ("Kontroller felt som må oppdateres.", "Check fields marked for update."),
    "word_outside_body": ("Les også innhold utenfor brødteksten.", "Inspect material outside the body."),
    "word_author": ("Sjekk forfatterfeltet i Word.", "Check the Word author property."),
    "word_editor": ("Sjekk hvem som sist lagret Word-filen.", "Inspect the last editor property."),
    "pdf_author": ("Sjekk forfatterfeltet i PDF-en.", "Check the PDF author property."),
    "markdown_identity": ("Sjekk identitetsfelt i dokumenthodet.", "Inspect identity fields in the Markdown header."),
    "possible_email": ("Sjekk mulig e-postadresse.", "Inspect a possible email address."),
    "possible_student_id": ("Sjekk mulig studentnummer.", "Inspect a possible student number."),
    "possible_orcid": ("Sjekk mulig ORCID.", "Inspect a possible ORCID."),
    "draft_marker": ("Se etter uferdig tekst.", "Check for unfinished text."),
    "missing_citation": ("Avklar kildebehovet.", "Check the missing citation marker."),
    "broken_field": ("Kontroller en brutt feltkobling.", "Inspect a broken field reference."),
    "duplicate_caption": ("Kontroller gjentatt nummer.", "Check the repeated caption number."),
    "caption_unseen": ("Finn tilhørende figur- eller tabelltekst.", "Locate the corresponding caption."),
    "mention_unseen": ("Sjekk om teksten viser til nummeret.", "Look for a reference in the text."),
    "location_unknown": ("Finn avsnittet i denne versjonen.", "Find the paragraph in this revision."),
    "recheck_quote": ("Etterprøv sitatet og plasseringen.", "Recheck the excerpt and its location."),
    "section_empty": ("Kontroller om delen er tom.", "Check the apparently empty section."),
    "section_missing": ("Fant ingen tilsvarende overskrift.", "No matching heading found."),
    "section_unknown": ("Delen kunne ikke kontrolleres.", "Section coverage is uncertain."),
    "section_ambiguous": ("Flere overskrifter passer.", "Several headings match."),
    "exclusion_unlocated": ("Fant ikke delen som skal utelates.", "Could not locate the excluded section."),
    "exclusion_ambiguous": ("Flere deler kan være unntatt.", "Several sections match the exclusion."),
    "word_scope_unsupported": ("Kontroller hva som skal telles manuelt.", "Check the counting scope manually."),
    "words_unknown": ("Ordgrensen er uavklart.", "The word limit remains unverified."),
    "words_above": ("Ord over grensen", "Words above the limit"),
    "words_below": ("Ord under minstekravet", "Words below the minimum"),
    "criterion_removed": ("Et tidligere krav mangler.", "An earlier criterion is absent."),
    "criterion_changed": ("Kravet er endret. Vurder på nytt.", "The requirement changed. Assess afresh."),
    "criterion_gap": ("Finn belegg for det manglende leddet.", "Locate the missing part of the argument."),
    "criterion_move": ("Kontroller utdrag og sted i resonnementet.", "Recheck the reasoning excerpt and location."),
    "criterion_anchor": ("Fest vurderingen til et utdrag.", "Anchor this judgment in a draft excerpt."),
    "criterion_reason": ("Forklar hvorfor utdraget oppfyller kravet.", "Explain how the excerpt addresses the criterion."),
    "criterion_partial": ("Delvis oppfylt ifølge vurderingen.", "Recorded as partially met."),
    "criterion_unknown": ("Avklar vurderingsgrunnlaget.", "Check what evidence is available."),
    "criterion_missing": ("Kravet er ført som manglende.", "Recorded as missing."),
}


def render(report, language):
    index = ("nb", "en").index(language)
    complete = report["scope"] == "complete"
    count = report["words"]["count"]
    coverage = ("Hele det oppgitte grunnlaget", "All declared material") if complete else (
        "Delvis grunnlag", "Partial coverage")
    rows = [f"{coverage[index]} · {count} {('ord', 'words')[index]}"]
    if report["gaps"]:
        rows.append(("Ufullstendig tekst", "Incomplete extraction")[index] + " · " + ", ".join(report["gaps"]))
    if "revision" in report:
        delta = report["revision"]
        for key in delta["added"]:
            rows.append(key + (" · Nytt krav", " · New criterion")[index])
        for change in delta["changed"]:
            if change["change"] == "review_again":
                rows.append(change["id"] + (" · Etterprøv den nye vurderingen.", " · Recheck the revised judgment.")[index])
    for finding in report["review"]:
        check = finding.get("check", "")
        if language == "nb" and finding["code"] in ("caption_unseen", "mention_unseen", "duplicate_caption"):
            check = check.replace("table ", "tabell ").replace("figure ", "figur ")
        details = [check, *finding.get("locations", [])]
        if "exclusion" in finding:
            details.append(("Unntak ", "Exclusion ")[index] + str(finding["exclusion"]))
        details.append(MESSAGES[finding["code"]][index])
        if "difference" in finding:
            details.append(str(finding["difference"]))
        rows.append("- " + " · ".join(filter(None, details)))
    if not report["review"] and not report["gaps"]:
        rows.append(("Ingen avvik funnet i de valgte kontrollene.",
                     "No issues found in the selected checks.")[index])
    if "anonymity" in report:
        rows.append(("Kontroller navn, egenskaper og vedlegg manuelt før anonym levering.",
                     "Review names, file properties and attachments manually before anonymous submission.")[index])
    rows.append(("Les innholdet opp mot kravene.", "Read the content against the requirements.")[index])
    return "\n".join(rows)
