# Check a submission locally

<a id="kontroller-en-innlevering-lokalt"></a>

Start with the [final review](sluttkontroll.md). Read the actual response, identify the assignment's requirements and state which parts were supplied. A quick file audit is useful for multiple requirements, Word editing or a final comparison of two drafts. Preserve the original when the user requests review only.

<a id="slik-gir-du-tilbakemelding"></a>
## Give useful feedback

1. Lead with the issue that matters most for submission. Explain the first action and why. Separate requirements from your advice.
2. State the scope: for example, “I read section 2 and appendix A. The assignment also requires a reference list, which was not in the excerpt.”
3. For each consequential finding, give the requirement, location, assessment and one concrete next step. Use the learner's or subject's terms; omit personal information. Do not predict a grade from the number of flags.
4. After a revision, recheck the changed passage and consequences elsewhere. Follow the same steps if working manually without Python.

<a id="to-utkast-med-samme-krav"></a>
## Compare two drafts against the same requirements

Run [sjekk_innlevering.py](../scripts/sjekk_innlevering.py) from the skill folder with Python 3.10 or later. The fictional [draft](../assets/innlevering/utkast.md) and [revision](../assets/innlevering/revidert.md) share a [requirements file and recorded judgments](../assets/innlevering/krav.json). Use `--complete` only if all relevant parts were supplied.

~~~sh
python -X utf8 scripts/sjekk_innlevering.py assets/innlevering/utkast.md --requirements assets/innlevering/krav.json --complete --text en
python -X utf8 scripts/sjekk_innlevering.py assets/innlevering/revidert.md --requirements assets/innlevering/krav.json --complete --text en
~~~

| Check | Draft | Revision |
| --- | --- | --- |
| 80–115 words with the example's exclusions | 55 words, 25 below the minimum | 94 words |
| Table reference | L7 cites table 2; caption L9 is for table 1 | L7 and L9 use the same number |
| Unfinished text | TODO at L18 | Marker removed |
| Judgment after reading | The claim that four stopped needs individual-level responses | The revision reports nonresponse and narrows the conclusion |

The final judgment requires reading. Compare [A1](../assets/ordliste-A1.txt) and [B3](../assets/ordliste-B3.txt): a change from nine to five reported users does not reveal who changed habits. For source wording, use [quotation and quantity checks](kildebelegg.md).

<a id="bruk-på-egen-fil"></a>
## Use your own file

~~~sh
python -X utf8 scripts/sjekk_innlevering.py submission.docx --cross-references --anonymous --text en
~~~

Omit `--text en` for JSON or choose `--text nb` for Norwegian Bokmål. Files stay local. Exit code 0 means no alerts **within the selected scope**; 1 means findings or extraction gaps and 2 means invalid input or a read error. A partial report can have zero alerts.

- **Plain text and Markdown.** `L5` means line 5 in the UTF-8 file. Markdown supports common headings, simple pipe tables and fenced code blocks. A simple front matter block between `---` and `---` or `...` is excluded from the word count along with fenced code. If the front matter is unterminated, coverage is partial. Check other extensions manually.
- **Word.** `P5` means the fifth body paragraph, including empty and table paragraphs; it is not a page number. The checker reads saved field values, includes inserted text and excludes deleted and directly hidden text. Review tracked changes, comments, headers, footers, notes and text boxes in Word itself. See [Office files](office-filer.md) before editing.
- **PDF.** `PDF2-L5` means extraction line 5 on physical page 2, counting the cover. This requires `pypdf` and has no OCR. Inspect tables, reading order and pages without a readable text layer in the original. Check headings and word-count exclusions manually for plain text and PDF.
- **Anonymous submission.** `--anonymous` scans selected patterns for student numbers, email and ORCID in filenames and read text, and author fields in Word and PDF (plus last editor in Word). In Markdown it reports line numbers for common front matter keys such as `author`, `email`, `orcid` and `affiliation`. A key can trigger a finding even if its value is blank.
- **Word headers and notes.** With `--anonymous`, visible text in ordinary headers, footers, footnotes and endnotes is also checked but excluded from body word count. `footer1-P2` is the second paragraph in stored footer `footer1`; confirm where it appears in the document. Also check names in the body, filename, comments, tracked changes, hidden properties, links, images and attachments. Zero flags do not eliminate the need for a privacy review.
- **Numbering.** `--cross-references` compares simple numbered figure and table captions, such as “Tabell 1. Antall”, with mentions such as “se tabell 1”. Inspect compound references, ranges and unnumbered figures manually. Examine the figure itself before judging its content.

<a id="lag-en-kravfil-ved-behov"></a>
## Create a requirements file when needed

Copy the example into a private workspace; remove irrelevant requirements and replace fictional judgments. Supply it using `--requirements`. All top-level sections are optional; use those that apply.

- `words` accepts optional integer `min` and `max`. Headings and tables count unless `include_headings` or `include_tables` is `false`. `exclude_sections` lists headings; the exclusion includes subsections until the next heading at the same or higher level. Ambiguous matches leave the limit unresolved. Compound words, characters, decimals and citations may count differently in the submission system; decide boundary cases with the institution's counter.
- `cross_references` enables number checks and can set its own `exclude_sections`, for example the bibliography.
- `sections` has a unique `id` and alternative `titles` for each part. `located` reports where a nonempty section was found; read it to see whether it does what the task requires.
- `criteria` records one reader judgment per `id` and `requirement`. Use `met` or `partial` with a `location` and ideally a brief `quote` from the same paragraph. Without a quote, only the location is checked. Give a `reason` for `missing` or `not_applicable`; choose `unknown` when uncertain. Put an optional next step in `action`. Use neutral IDs without names.
- In JSON, `recorded` is the reader's judgment and `status` indicates whether it can stand within the check's scope. Without full coverage, `missing` remains `unknown`. Moved or edited quotations require renewed review. The output does not copy requirements, quotes or actions; use the ID to locate them in your private file.
