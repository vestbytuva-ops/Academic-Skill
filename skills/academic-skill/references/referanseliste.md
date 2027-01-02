# Audit references and citations

<a id="referanseliste-og-henvisninger"></a>

Use this when the user wants to reconcile in-text citations with a reference list or find possible duplicates. Follow [reference styles](referansestiler.md) for APA 7, Harvard, IEEE, Vancouver and an editable Word bibliography. To assess what a source says, use [source appraisal](kildekontroll.md) as well.

<a id="sjekk-begge-veier"></a>
## Check in both directions

1. Identify the manuscript and the list that belongs to it. Apply the required style and edition. A whole Zotero library can intentionally include works absent from the manuscript.
2. Find citations in the text, notes, captions, tables and appendices within scope. Split grouped citations into individual sources. Record each location and link the source to an entry by key or bibliographic fields. Check for confused editions and same-author, same-year works.
3. Check the other direction. Report missing entries, ambiguous keys, possible duplicates and uncited entries separately. Distinguish a reference list from a broader bibliography of background reading. Confirm duplicates against originals before deleting anything.
4. Check formatting, ordering and punctuation against the chosen style guide. Keep unusual fields until they are resolved; do not guess a missing DOI, date or page number. See [English academic writing](english.md) for an English-language submission. Check that each cited source actually matches the claim and the edition used; a matching key alone is not evidence of support.
5. State which documents were read, which records were looked up and what remains unresolved. Checking a citation-to-entry link is not the same as verifying a source's identity or reading the passage supporting a claim.

**Example.** The manuscript cites `A1` and `B3`; its list contains `A1`, `b3` and `C4`. Check whether `B3` and `b3` refer to the same work before changing either. Determine whether `C4` is agreed background reading. Preserve the original during review.

For a comparison of title, authors and year with registry data or for correction and retraction notices, use [DOI checks](doi-kontroll.md). Start locally; online lookups require the user's authorization.

<a id="lokal-kontroll-av-strukturerte-data"></a>
## Check structured data locally

Use the [reference checker](../scripts/sjekk_referanser.py) with Python 3.10 or later. Export the relevant items as CSL JSON, for example from Zotero. Each entry needs an `id`. Use the same key system in the manuscript and export: numeric IDs in one library need not match BibTeX keys in another.

~~~sh
python -X utf8 scripts/sjekk_referanser.py sources.json
python -X utf8 scripts/sjekk_referanser.py sources.json --document manuscript.json
~~~

The first command reports repeated IDs and possible DOI duplicates after simple normalization; `review` numbering starts at 1 in the export. The second also compares the keys with `Cite` elements in Pandoc JSON **before** `--citeproc` processing. You can generate both inputs from a local copy of the [LaTeX example](latex-manuskript.md). Run in the project directory with all included files and choose unused output filenames. Work only on projects you are allowed to process locally.

~~~sh
pandoc --from=bibtex --to=csljson --fail-if-warnings kilder.bib -o sources.json
pandoc --from=latex --to=json --fail-if-warnings manuskript.tex -o manuscript.json
~~~

If Pandoc is available, supply a Markdown manuscript directly using `--markdown manuscript.md`. Give the script paths relative to the directory where it runs. The LaTeX example should yield one citation to `lesesal2026`. When references are embedded in document metadata, collect them in the CSL list and use a working copy without the embedded entries.

- `missing` lists absent keys with locations in metadata or a numbered body block. A block number is not a page number.
- `unused` lists entries neither cited nor explicitly included through `nocite`. `@*` in `nocite` includes the whole list. `citation_count` counts each separate key in a group.
- Exit code 0 means no discrepancy was found **in the check performed**; 1 means review is required and 2 means invalid or unreadable input. The checker does not make online requests or modify files.

Check that citations survived conversion. Spot-check custom macros, notes and captions. Hand-written “(Hansen, 2024)”, a scanned PDF or preformatted text can lack machine-readable citations; use the manual procedure above when needed, even if Pandoc or Python is unavailable.
