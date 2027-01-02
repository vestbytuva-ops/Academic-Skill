# Research from question to revision

<a id="forskningsarbeid-fra-spørsmål-til-revisjon"></a>

Use this for a research project, literature review or peer-style review of a manuscript. Start at the stage the user needs. Follow the [shared working principles](arbeidsgrunnlag.md) and [source appraisal](kildekontroll.md) when sources are available.

<a id="avgrens-spørsmålet-og-søket"></a>
## Define the question and search

Write a question that identifies the phenomenon, context and what can be answered. Identify which sources, measurements or observations could change the answer. For an original study, separate planned analyses from completed analyses in the research log. Date changes to the question, sample or analysis and record why they were made.

Use [deep research](deep-research.md) to investigate conflicting results, compare alternatives or continue from an earlier research log. Use [research search](research-search.md) for web searches, citation trails, counterevidence and sources with a common origin. Use [study selection](litteraturutvalg.md) for search strings, eligibility criteria and counts from hits to studies. Describe a limited or incomplete search by its actual coverage.

<a id="spor-belegg-fra-påstand-til-tekststed"></a>
## Trace a claim to the source passage

Record the version read, author and year when known, and DOI, URL or local filename. If a preprint and an article describe the same study, record that relationship in the selection log. Keep metadata, abstracts, excerpts and full texts distinct. Give each numbered finding or quotation a page, section, table, figure or row locator from the material actually read.

Use the [fictional research ledger](../assets/forskningslogg.json) when several claims need checking. `sources` records sources and actual access; `claims` records checkable statements and evidence. Set `access` to `full-text`, `excerpt`, `abstract`, `metadata` or `missing`. Each `evidence` link points to a source ID. Set `assessment` to `supports`, `limits`, `contradicts` or `pending`, and use `location` for the passage actually read. Before submitting a manuscript, check references and bibliography in both directions and reopen the cited passages.

Run the [ledger checker](../scripts/sjekk_forskningslogg.py) with Python 3.10 or later. It checks recorded links and locators and identifies items needing review; it cannot decide whether a passage supports a claim. Without Python, keep the same record in a Markdown table.

```sh
python scripts/sjekk_forskningslogg.py assets/forskningslogg.json
```

For video, record the version, actual access and time range. Use [video evidence](video-research.md) to check a local caption file without uploading it.

To check wording and numbers, add `quote` to each evidence item and bind local source files with `--source`. Follow the [quotation and quantity guide](kildebelegg.md) for the procedure and its limits.

<a id="skriv-gjennomgå-og-revider"></a>
## Write, review and revise

Outline each section's role in the argument. Connect findings to an analysis actually performed or a source actually read before interpreting them. Keep estimates, denominators, units, qualifications and alternative explanations close to the result. Follow the [writing guide](skriving.md) and the relevant subject or journal requirements.

In a separate pass, read like a critical peer reviewer. Test the strongest alternative explanation and whether the method and data support the claim's scope. For each problem, identify the manuscript location, its effect on the conclusion and a change or missing evidence that could resolve it. Prioritize validity over wording. This review is advice to the author, not a journal decision.

For received comments, use [reviewer responses](fagfellesvar.md) to answer each point and check it against the revised manuscript. Keep a short revision log with the objection, decision and new location. Make substantive changes visible in a diff or separate revision where appropriate. Identify open questions. Leave responsibility for the method, interpretation and any AI-use disclosure with the user, under the rules of the assignment or publication venue. Finish with the [final review](sluttkontroll.md).
