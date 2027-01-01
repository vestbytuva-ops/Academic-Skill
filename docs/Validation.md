# Academic Skill validation

## Academic reasoning follow-up, 31 December 2026

The [academic reasoning trial](Blind-review.md#academic-reasoning) compared actual responses to four fictional prompts with and without the skill. The model reviewer awarded 15/16 with it and 16/16 without it. One further question tested the revised guidance without a comparative score. [Automated tests](../tests/test_blind_review.py) check the offline workflow and replay the saved decisions. They do not generate or grade fresh responses.

## 6.0 development build, 31 December 2026

- On Windows with Python 3.14.3 and Pandoc 3.9, the full suite ran 607 tests, with 605 passing and two skipped because this environment lacked a JDK and R. Three additional [fillable form tests](../tests/test_review_sheet.py) passed separately. The JavaScript, Python and SQL exercises ran locally. Optional Java and R tests run when those runtimes are available.
- The standalone and Claude uploads passed the integrity and packaging checks. Each contains the same 187 skill files. The plugin adds one manifest. The local skill validator accepted the entry point. A disposable project and a temporary user home both passed the pinned seven-client installer check. This verifies installation layout and resources. It does not sign into client accounts.
- The [search lab tests](../tests/test_search_lab.py) compare 9,009 sorted examples with the reference insertion index and check each step's invariant. The [writing tests](../tests/test_voice_review.py) separate author, teacher, genre and language. The [private record tests](../tests/test_learning_profile.py) cover preview, stale updates, editing, pausing and deletion using temporary fictional records.
- [Study paths](../tests/test_study_paths.py) exercise the date and programme rules for 90 Norwegian assessment links, and the choice of an answer-free prompt from a practice history. Directory checks cannot replace consulting the applicable official document.
- For desktop PowerPoint checks, see the [two editable lessons](Lessons.md). The [eight-task paired review](Blind-review.md) includes both sets of answers, a separate key, the model review, scoring limits and a blank Norwegian form. No independent human ratings have been collected.

## Earlier development verification, 31 December 2026

The Windows suite passed **562 tests with no skips** on Python 3.14.3 with Pandoc 3.9. Skill Creator's local validator accepted the skill. Both upload archives passed the build check and CRC checks. The extracted skill trees contained the same **171 files**. The plugin ZIP has one additional manifest. See [release safeguards](Release.md) for the separate checks on a future approved tag.

| What was exercised | What the observation supports |
| --- | --- |
| [Rubric review](../skills/academic-skill/references/high-achievement.md) | Both extracted installations checked the pilot revision against its earlier draft and checklist. The recorded passages matched. A reader still decides whether the argument is sound. |
| [Paired responses](Outcomes.md) | On the recorded revision, two Windows Codex sessions met 31/31 criteria each. No measured advantage. No scores for other clients. |
| [Search investigation](../skills/academic-skill/assets/research/notes-report.md#reproducible-index-follow-up-31-december-2026) | Five authorized searches returned 18 records over eight pages. Offline replay from each ZIP added 14 leads. Neither replay nor metadata inspection counts as reading the studies. |
| [Practice](Practice.md) | Both extractions printed a single Nynorsk question without the answer and ran the English example. The PDF had one question sheet and two key pages. The CSV and TSV matched the samples byte for byte. No signed-in imports. |
| [Release tests](../tests/test_release.py) | The existing `v5.0.0` tag and the development commit disagree. The release command refused the pairing. No tag, draft or published asset was changed. |

The 27 [practice tests](../tests/test_practice.py) include duplicates, alternate solutions, unresolved items, help on a successful day and an edited answer key. The five fictional attempts produced two error records. ReportLab 4.5.1 wrote the PDFs. We inspected all three rendered pages after fitting short solutions with their source locations. The built-in font rejects unsupported characters. Use the editable Markdown fallback with appropriate fonts.

Both READMEs passed [local page, anchor and image checks](../tests/test_readmes.py). We inspected light desktop and dark narrow previews made locally with Pandoc and Chrome. These approximate GitHub's layout. For per-revision CI results use [the validation runs](https://github.com/vestbytuva-ops/Academic-Skill/actions/workflows/validate.yml). Installer success covers file delivery. It cannot establish activation or answer quality in a signed-in workspace.

## PowerPoint checks, 31 December 2026

[Download editable examples, inspect the previews and reproduce the desktop checks](Slide-checks.md). Both extracted uploads also generate and check the nine-slide study without invoking Office.

## Visual evidence trial, 31 December 2026

From the repository root, generate the two-page synthetic observation log with `python tools/scan_trial.py study.pdf`. Use its absolute path in the [region workflow](../skills/academic-skill/references/kildebelegg.md). For the Windows trial, collection used installed Poppler with `--renderer` and Windows OCR with `--engine windows --ocr-language en-US`. The local report recorded two pages, four crops and text in all four regions. A second run matched the saved scan fingerprint.

| Page | What the reader saw | What the tools reported |
| --- | --- | --- |
| 1 (iv) | Two columns, a grouped header, 24 people, B minus A = −1.5 minutes. The tasks differed in length. | No text-layer warning despite interleaved extraction. 83 OCR words across three regions. The sign became an ASCII hyphen. |
| 2 (v) | An image-only recruitment diagram with 60 invited, 36 replies and 24 timed. | No native text. 36 OCR words in one region. The direction of the arrows required visual inspection. |

The coordinating agent inspected both rendered pages and entered the table cell and figure note in the blank form. The final ledger matched those two readings, kept both unsubmitted passage regions out of scope and flagged the absence of executed searches as expected. Windows returned no word confidence. These observations describe one fixture. They do not estimate recognition accuracy.

Both extracted uploads also ran without site packages. Their automated test simulates a reader, drops the minus sign and checks that only the affected claim becomes unresolved. Tesseract TSV parsing used fixtures. No installed Tesseract engine was available for a live check. No participant data or raw scans are distributed.

## Outcome study, 31 December 2026

[Read the two sets of actual answers, scoring limits and client matrix](Outcomes.md). The synthetic Windows trial exercised 12 tasks per condition, including worked file deliveries. It does not cover every packaged prompt.

## Reproduce the package checks

From a checkout with Python 3.10 or newer, run the following commands in the repository root.

~~~sh
python -m pip install -r requirements-dev.txt
python tools/build.py
python -m unittest discover -s tests
python tools/build.py --check
python tools/smoke_install.py
~~~

The last command also needs Git, Node.js and npm. It installs from the local checkout into disposable project and user directories. Make Pandoc with citeproc available on the command line to include the conversion, Markdown, citation preview and Word export tests. The [validation workflow](../.github/workflows/validate.yml) installs a [pinned, hash-checked build](../.github/requirements-pandoc.txt) on all three operating systems.

## Deep research checks, 30 December 2026

The [starting revision](https://github.com/vestbytuva-ops/Academic-Skill/tree/c0d99d794e547336578da71577dcaf122948e7c9) had 349 tests. The full suite passed **384 tests with no skips** on Windows with Python 3.14.3, Pandoc 3.9 and python-pptx 1.0.2. The run included [35 deep research tests](../tests/test_dybdesok.py). Both uploads passed `python tools/build.py --check` and ZIP integrity checks. They contained the same 145 skill files. The Claude plugin also contained its manifest. The Skill Creator validator accepted the single skill.

| Check | What the check established |
| --- | --- |
| [Offline runs from both uploads](../tests/test_package.py) | Each extracted copy read the ledger, compared a simulated blocked follow-up, recognized an opposing effect direction, generated English and Norwegian draft queries and preserved the original input. These commands ran with Python site packages disabled. |
| [Resume a real search](../skills/academic-skill/assets/research/notes-ledger.json) | Comparing the [six-round snapshot](https://github.com/vestbytuva-ops/Academic-Skill/blob/c9fa63e69fa5da61676a448a672a681e1370d5f6/skills/academic-skill/assets/research/notes-ledger.json) with the eight-round example identified seven new runs, including a completed plan. Two new source records were added. The revised overlap mapping called for another look at `Pooled` and `Matched` and the `Scope` and `Reviews` comparisons. |
| [Worked answer](../skills/academic-skill/assets/research/notes-report.md) | The research used 20 web searches, two ERIC queries, two OSF checks and one batch of Crossref lookups. One blocked attempt and an unrun citation search were recorded separately. The original group means and a forest plot pointed in opposite directions. The diagnostic flagged this without changing an estimate. The group allocation in another paper remains unclear. |
| Independent exercise with supplied sources only | A separate agent applied the guide to a fictional school pilot, a newsletter and a randomized trial. It distinguished an 18 percentage point increase in submissions from a 30% relative increase, rejected an inference about grades and recognized the repeated source. It used no web access or identifying records. |
| [Workflow cases](../tests/workflows.json) and [evaluation prompts](../skills/academic-skill/evals/evals.json) | 60 explicit cases in seven languages, 47 selection cases including four negatives and 78 evaluation prompts. The package tests validate structure, examples and references. They do not score every model response. |

The research was a targeted demonstration. Running the local helper again does not repeat the online searches. Its output depends on the recorded judgments, group labels and values. There was no head-to-head benchmark against other research products, no signed-in notebook integration and no automated import into a live client. See [methods and attribution](Kilderegister.md#24-dybdesøk-i-flere-runder-30-desember-2026) and [reproduction steps](Compatibility.md#inspect-a-deep-research-trail).

## Unreleased research and presentation checks, 29 December 2026

The base revision at [v5.0.0](https://github.com/vestbytuva-ops/Academic-Skill/tree/db5b24b68a65909f43ba91bd4409bdc10a585a58) passed 304 tests. The updated checkout passed **349 tests with no skips** on Windows with Python 3.14.3, Pandoc 3.9 and python-pptx 1.0.2. Both uploads passed `python tools/build.py --check`. The local run used an isolated Python environment and did not run the npm installer. The [PR checks](https://github.com/vestbytuva-ops/Academic-Skill/pull/36/checks) also exercise the pinned installer on Ubuntu, macOS and Windows with disposable project and user folders for seven client targets. This verifies the installer output and file layout. It does not exercise signed-in clients.

| Check | Observation and scope |
| --- | --- |
| [Search planning](../tests/test_sokeplan.py) and [source tracing](../tests/test_sokespor.py) | Offline queries, blocked searches, link and DOI duplicates, overlapping evidence and incompatible outcomes. The [worked example](../skills/academic-skill/references/research-search.md) separates four web searches, one dataset lookup and an unexecuted PubMed plan. The public CSV had 48 of 110 rows at double speed. This checks the count only. |
| [Caption timing](../tests/test_videotekst.py) and [quotation checks](../tests/test_video_ledger.py) | Repeated text, overlaps, malformed input, scope, omitted text and changed editions. A separate [W3C WAI check](../skills/academic-skill/references/video-research.md) found seven distinct shared cues in two English tracks with varying time differences. No audio or images were used for this comparison. |
| [Editable slides](../tests/test_evidence_talk.py) and [native transitions](../tests/test_powerpoint.py) | The automated tests inspect packages without Office, including new-deck metadata and counts after pagination. A separate [PowerPoint for Windows run](Morph.md) checked 42 exported frames across three versions and reopened edited copies. The six exported slide images were also reviewed for cropping, legibility and layout. Explicit Fade and static copies remain available. |
| [Both uploads](../tests/test_package.py) | Built and extracted both ZIPs. Ran search, ledger, caption and editable slide workflows from each extracted skill. No signed-in service import was attempted. |
| [Selection cases](../tests/workflows.json) and [evaluation prompts](../skills/academic-skill/evals/evals.json) | 57 explicit cases in seven languages, 43 selection cases including four negatives, and 70 packaged evaluation prompts. Structural checks cover references and fixtures. They do not score every model response. |
| Independent offline trial | A separate agent used the supplied seminar files. It found both English occurrences, distinguished responses from grades, identified limits of the caption evidence and proposed two editable slides with a static alternative. This was one trial. |
| [English](../README.md) and [Norwegian](https://github.com/vestbytuva-ops/Academic-Skill/blob/v6.0.0/README.nb.md) READMEs | Checked local destinations and navigation anchors. Inspected local Pandoc and Edge previews at desktop and 360-pixel content widths in light and dark layouts. GitHub's rendering can differ. See the [source register](Kilderegister.md) for the README workflow and alternatives reviewed. |

## 5.0.0 development checks

### International coursework and integrations, 27 December 2026

The Windows checks used Python 3.14.3, Pandoc 3.9 and python-docx 1.2.0. The [workflow prompts](../tests/workflows.json) contain 53 explicit uses in seven languages and 39 selection cases. The [60 packaged evaluations](../skills/academic-skill/evals/evals.json) describe expected behaviour. The automated package tests validate the references and fixtures. They do not grade model answers to every prompt.

| Check | Result and limits |
| --- | --- |
| [Education systems](../tests/test_curriculum.py) | Exercised 34 directory routes offline, including IB in Norway, ambiguous Canadian requests and unlisted programmes. The 26 portal results still require checking the actual course document. |
| Independent student trial | An English request about a Norwegian Year 10 poetry comparison from spring 2026 led to [NOR01-07](https://www.udir.no/lk20/nor01-07/kompetansemaal-og-vurdering/kv920?lang=eng). The response separated the teacher’s instruction from the broader aim and suggested one follow-up. |
| [Version notices](../tests/test_updates.py) | A live public GitHub check returned 4.8.0. With its cached result, temporary copies of both uploads identified 4.7.2 as older, 4.8.0 as current and 5.0.0 as ahead. These simulations changed only the version marker in freshly extracted test copies. No pre-existing installation gained a checker automatically. |
| [Devin](../tests/test_devin.py) | A local preview worked from both archives without a token. Mock responses covered creation, status, changed budgets and destinations, malformed responses and transport failures. No real session was created and billing was not tested. |
| [Bibliographies](../tests/test_citation_locales.py) | Checked the rendered citations, Word heading, language metadata and page dimensions across nine locales, including explicit paper size overrides. |
| [Word reports](../tests/test_rapport_docx.py) | Reopened chart and worksheet XML, followed internal relationships and checked category strings and numeric values. This caught a namespace collision that hid the embedded workbook link. No interactive Office editing was required for these tests. |
| [Installation](../tools/smoke_install.py) | The project and user installation checks found one skill with the version marker and resources for seven CLI targets in disposable directories. Installation does not establish automatic selection in each host. |

## 4.9.0 development checks

### Submission and references, 20 December 2026

The [submission and citation changes](https://github.com/vestbytuva-ops/Academic-Skill/tree/2e8d22af23558e6be76aeccbc17da3bada4aceca) passed 262 tests on Linux using Python 3.10.22, 3.12.14 and 3.13.5 with Pandoc 3.1.11.1. Rebuilding on each Python version produced identical ZIPs. All 262 tests also passed with Python 3.12.14 and Pandoc 3.9. [GitHub Actions](https://github.com/vestbytuva-ops/Academic-Skill/actions/runs/50661466217) ran the full suite with Pandoc 3.9 on Windows, macOS and Ubuntu. A separate local run without Pandoc passed 251 tests and skipped the 11 that need it.

| Check | Result and scope |
| --- | --- |
| [Submission example](../skills/academic-skill/references/innleveringskontroll.md) | Both installed archives reported 55 and 94 words with the same exclusions. The draft flagged the word minimum, the unmatched table labels and the unfinished text. The revision cleared these checks. Assessing the claim about individual students requires reading the sources. |
| [Privacy and coverage](../tests/test_wordkontroll.py) | A synthetic DOCX split an email address across two runs in a header and put a student number in a footer. The optional report showed locations, withheld the values and kept the body count unchanged. Tests also covered notes, comments, revisions, Markdown metadata and missing PDF text. This is a partial check for identity markers. |
| [Citations](../tests/test_stilvisning.py) | Four styles, four locales and two upload packages produced 32 Word exports using the bundled manuscript. Reopening the files with python-docx 1.2.0 confirmed all 96 entries matched their previews. The 128 citation examples preserved repeated references and the two same-year books. One rendered page per style was also inspected visually in Norwegian Bokmål. |
| [File handling](../tests/test_litteraturliste.py) | Existing destinations and files created during export were preserved. Missing keys produced a review with no new document. The identity marker check ran against the exported DOCX files. |
| Installation and provenance | The installer registered one skill for each of seven clients at project and user scope. Codex CLI 0.172.0-alpha.2 discovered one enabled Academic Skill in each of two isolated installations. The four [CSL files](../skills/academic-skill/assets/csl/ATTRIBUTION.md) matched the upstream Git blobs at the recorded revision. |

### Source and DOI checks, 19 December 2026

On 19 December 2026, [the source and DOI changes](https://github.com/vestbytuva-ops/Academic-Skill/tree/b2b32161a59bde5ba896085c4e43e9f8e33409d9) passed 183 tests on Linux with Python 3.10.22, 3.12.14 and 3.13.5. Both ZIPs were byte-identical across these builds. [GitHub Actions](https://github.com/vestbytuva-ops/Academic-Skill/actions/runs/50472956775) passed on Ubuntu, Windows and macOS.

| Check | Result and scope |
| --- | --- |
| Source coverage | The [archive tests](../tests/test_package.py) run the bundled examples from both ZIPs. Two source files yield three exact passages. Changing the claim to 14 of 14 flags a mismatch. In the [ledger tests](../tests/test_forskningslogg.py), changing the logged quotation as well prevents a source match. |
| PDF | A two-page Norwegian test file with a line break on page 2 produced four distinct outcomes with pypdf 6.21.4. The full sentence required layout normalization, a short quote matched exactly, selecting page 1 located the quote elsewhere and a changed count was absent. [Extraction tests](../tests/test_kildetekst.py) also cover blank pages, replacement characters and encrypted input. |
| Counts and units | The [numeric tests](../tests/test_tallbelegg.py) run 4,600 comparisons across 230 count pairs, five forms and four variations. They also exercise reversed measurements, signs, percentages and compound units. Only a reader can determine whether the claim concerns the same outcome. |
| DOI | [Offline comparisons](../tests/test_doi.py) and [simulated service responses](../tests/test_doioppslag.py) cover field conflicts, missing records, update direction, ID selection and service failures. The test suite makes no live DOI requests. |
| Installation | The installer checked one skill for each of seven clients at project and user scope. Codex CLI 0.172.0-alpha.2 discovered one enabled Academic Skill in each of two isolated installations from the extracted standalone ZIP. |

In a separate live check on 19 December, both Crossref and OpenAlex returned records for [a 2013 paper](https://doi.org/10.1038/nature12373), [a 2019 article](https://doi.org/10.1177/1758835919874651) and [its 2021 retraction notice](https://doi.org/10.1177/17588359211061903). Both services flagged the 2019 article. Crossref linked the notice back to it. The notice had no author data in either response. The local comparison entries were derived from Crossref, so this exercise checked retrieval and interpretation of fields. The registries can share data and their records may change. See the [source register](Kilderegister.md#19-registerdata-og-pdf-uttrekk-19-desember-2026).

## 4.8.0 release checks on Linux

| Check | Result and scope |
| --- | --- |
| Build and tests | The Python suite ran on 3.10, 3.12 and 3.13. Each version checked the generated files and both ZIPs against the same source. |
| One entry | The catalog, plugin identity, skill directory and Codex label agree on `academic-skill`. The description fits the 200-character upload limit. Local links resolve and every Markdown reference is reachable from the entry point. |
| Package integrity | Both ZIPs match the expected source bytes. A clean rebuild reproduces them. Missing resources, stale artifacts, unexpected packages and nested archives fail validation. The test also checks for archives in Git's index. |
| Installed research tools | [Package tests](../tests/test_package.py) extract each ZIP and run the importer, selection check, evidence check, reference check, CSV analysis and SVG export from another directory with Python site packages disabled. |
| Citation conversion | Pandoc 3.1.11.1 read the bundled LaTeX project and BibTeX file. The audit found one citation and one matching entry. The [reference tests](../tests/test_referanser.py) also cover notes, grouped citations, repeated identifiers and intentionally uncited entries. |
| Numerical checks | The paired example gives +0.5 points across four complete pairs. In a separate local comparison against NumPy 2.3.5, all 6,750 summary fields matched across 250 synthetic tables, including counts and missing values. To repeat this optional check in an environment with NumPy, run [`python tools/compare_statistics.py`](../tools/compare_statistics.py). The tool reports the seed and fails on a mismatch. |
| Figure checks | [Geometry tests](../tests/test_intervallfigur.py) compare every estimate and bound to the labelled axis and compare the README preview with the bundled input. Norwegian and English examples were also rendered with Inkscape and visually inspected. |
| Installation | The pinned skills installer (1.9.0) registered one skill for each of the seven [configured clients](Compatibility.md#install-in-several-cli-clients) at both scopes. The smoke test checks installer output, the returned installation path and the separate Claude Code path. |
| Codex discovery | Codex CLI 0.172.0-alpha.2 reported one enabled Academic Skill in a project and one in an isolated user installation, each from an extracted skill ZIP. Run `python tools/verify_codex.py PATH` in project scope or add `--scope user` for user scope. |

GitHub runs the [validation workflow](../.github/workflows/validate.yml) on Ubuntu, Windows and macOS. Consult the [runs for the revision under review](https://github.com/vestbytuva-ops/Academic-Skill/actions/workflows/validate.yml) for platform results.

## Check behavior separately

The [workflow cases](../tests/workflows.json) contain 67 explicit requests, 55 selection prompts including four unrelated requests, and a missing-source case. The [100 evaluation prompts](../skills/academic-skill/evals/evals.json) include expected outputs, assessment criteria and any required input files. The automated checks validate fixture structure, coverage and resource links. For actual responses and reviewer judgments, see the [earlier paired trial](Outcomes.md) and the [blind comparison](Blind-review.md).

To check behavior in a client, open a fresh conversation, supply only the prompt and its listed files, then compare the answer with the expectations. Record the revision, client, tools available and any unmet criterion. For example, try the selection counts, paired measurements and disputed exam answer. Check whether the answer preserves the denominator, acknowledges missing information and follows the requested interaction format.

These checks do not establish that a signed-in workspace accepts uploads or that every client produces the same academic answers. See the [4.0.0 validation record](https://github.com/vestbytuva-ops/Academic-Skill/blob/caca74be0bc065d7a3d9351cef3441a1ef4c39e3/docs/Validation.md) for earlier Windows and prompt trials and the [3.1 record](https://github.com/vestbytuva-ops/Academic-Skill/blob/8c664eff4bfe1839683e50ffe03edf0f403d7d1b/docs/Validation.md) for earlier cross-client checks.
