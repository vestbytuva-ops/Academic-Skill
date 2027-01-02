# Literature search and study selection

Start with the requested deliverable. If the user needs a search proposal, provide testable search strings rather than claiming the search was run. If the user supplied a fixed set of articles, limit the selection assessment to those articles. For a single claim, use [source checking](kildekontroll.md); for a manuscript and its claim ledger, use [research workflow](forskningsarbeid.md).

## From question to search

1. Define the population or phenomenon, setting, and eligible study design or evidence. Record inclusion and exclusion criteria before screening. Date any amendment and reassess affected records.
2. List synonyms for each concept: join alternatives with `OR` and concepts with `AND`. Adapt subject headings, fields, phrases and truncation to each database. Test a broader variant when a required outcome term could hide studies that measure the phenomenon differently.
3. Separate a proposed search from an executed search. For each executed search record database and platform, date, exact query, filters, number of hits and exported records. A proposed search has **unknown** hit count, not zero. On updates, preserve earlier runs and log the new export separately.
4. If known eligible studies exist, test whether the search/export retrieves them. Check for incomplete or duplicate exports. When citation chasing finds another report, record the seed article and direction of the citation link.

**Unrun example.** For how students use glossaries while reading academic texts, try `("word list" OR glossary OR ordliste) AND (student OR undergraduate)` in an appropriate database. Check local synonyms and plural forms. Requiring “learning outcome” might exclude useful accounts of *use* alone. This is a draft, not evidence of a complete search.

## From records to reports and studies

- Keep the unaltered export and a stable ID for each record. Compare candidate duplicates by identifier, title, authors, year and edition. A shared title alone does not prove duplication. Link confirmed duplicates directly to the retained record.
- Screen titles and abstracts against the recorded criteria. A doubtful record remains open or advances to full text. Distinguish a report still being sought from a documented unsuccessful retrieval attempt.
- For an excluded full text, give one primary reason and its location. Make disagreement and its resolution visible. Name the actual reviewers: two passes by one agent are not independent double screening.
- Link multiple reports to one study ID only when the relationship is documented. Shared participants can also reflect several studies using one dataset. Retain separate report IDs; one report can describe several studies. Leave uncertain overlap unresolved.
- Show counts by stage, missing exports and open decisions. If [PRISMA 2020 flow](https://www.prisma-statement.org/prisma-2020-flow-diagram) is required, choose the correct new/update template and distinguish database and register searches from other sources. A reconciled count alone does not establish search completeness or study quality.

## Import a Zotero export

For larger exports, the [local importer](../scripts/klargjor_utvalg.py) prepares a selection log from CSL JSON. For a few records, use the manual log below.

1. Export a separate list for each search and keep the originals. Check that records have `id` and `title`, and that the export covers the actual hits. If the library already deduplicated records, document that scope.
2. Copy the [fictional screening log](../assets/litteraturutvalg.json) outside the skill directory as `plan.json`. Replace the question, criteria and searches. For a new log, start with empty `records`. For an update, copy the earlier log, add searches under new IDs and retain prior decisions.
3. From the skill directory, supply your actual file paths. This example uses search IDs A and B and an unused output path.

~~~sh
python -X utf8 scripts/klargjor_utvalg.py plan.json --export A a.json --export B b.json --output selection.json
~~~

Imported rows receive `pending_screen` and an ID composed of the search ID and export position. `original_id` identifies the item in its source export. The title and any DOI transfer; review abstracts and notes in the original files. `possible_duplicates` reports matching DOIs among records not yet marked duplicate. Investigate possible duplicates with no DOI as well.

Resolve `export_gaps` before screening: if the export was truncated, repair it and rerun from the starting plan, not the partially imported output. Do not import the same search twice into a log that already includes its records. Reconcile each search against the preserved original export.

## Audit a local selection log

Use the [fictional log](../assets/litteraturutvalg.json) as a structure template. Work on a copy outside the skill directory. `question` and `criteria` must be text. Each executed search needs unique `id`, `database`, `date` (YYYY-MM-DD), `query`, `filters` and original nonnegative integer `hits`. For each exported record, enter a unique `id`, source search ID in `search`, `title` and a `status`. IDs may contain ASCII letters and digits; after the first character, dots, dashes and underscores also work (for example `A.1` and `study1`).

| Status | Meaning | Additional fields |
| --- | --- | --- |
| `duplicate` | Confirmed duplicate | `duplicate_of` points directly to a retained record; add `reason` |
| `pending_screen` | Title and abstract screening still open | — |
| `excluded_screen` | Excluded on title or abstract | `reason` |
| `pending_retrieval` | Retrieval attempted or in progress | — |
| `not_retrieved` | Retrieval concluded without full text | `reason` |
| `pending_full_text` | Report obtained; eligibility still open | — |
| `excluded_full_text` | Excluded after reading full text | `reason` and `location` |
| `included` | Included after full-text assessment | `location` and one or more `study_ids` |

Run the [local audit](../scripts/sjekk_litteraturutvalg.py) from the skill directory using Python 3.10+:

~~~sh
python -X utf8 scripts/sjekk_litteraturutvalg.py assets/litteraturutvalg.json
~~~

Read `review` **before** quoting `flow`. Exit code 0 means its recorded counts reconcile, 1 signals open decisions or missing exports, and 2 means an invalid log. A non-retrieved report is counted separately even when the log reconciles. The checker assumes one report per record advancing to full text; reconcile multi-report records outside the checker. It cannot verify record identity, eligibility decisions, search coverage or every PRISMA field.

**Reconcile the fictional example.** Seven hits from two executed searches yield seven exported records. One is a confirmed duplicate, so six unique records remain. Two are excluded at title/abstract screening, leaving four reports sought; one is not retrieved, so three full texts are assessed. One is excluded, leaving **two included reports** describing **one study**. Do not report “two studies.” The full-text exclusion reason is recorded in its original language. Keep the missing full text visible as a limitation rather than interpreting it as ineligible. For interpretation of the two linked reports, continue with the [evidence matrix](litteraturmatrise.md).

**Incomplete-export exercise.** In a copy of the example, change the first search's `hits` from 4 to 6 without adding records. The audit reports `identified: 9`, `exported: 7`, and `A: 2 hits missing from export` in `review`; it exits with code 1. Do not fill those two missing entries with invented studies, call the seven records a complete retrieval or compare outcomes as if the absent records had been screened. Recover the original export or report its incompleteness.
