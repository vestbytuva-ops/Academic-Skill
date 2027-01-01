# Check a quotation, figure or quantity against its source

Locate the sentence in the user's draft. Split compound claims and keep the original wording of direct quotations. Work from the **right edition and language**. A number can be accurate while the inference is wrong. Use [critical appraisal](kildekontroll.md) for the argument and [video research](video-research.md) for authorized time-coded material. Captions alone cannot establish what was visible or audible.

## Give a useful correction

Read enough around each passage to recover its scope, population, date, headings, units and exceptions. Separate what the author reports, what you calculate and what remains an inference. Mark omissions and translations. For each problem give the draft location, source and locator, finding and smallest defensible replacement in the user's language. Keep the original intact for a review-only request.

In [report A1](../assets/ordliste-A1.txt), 9 of 14 students reported using the glossary during the past week.

| Draft claim | What the evidence permits |
| --- | --- |
| All 14 used it. | Replace with “9 of 14 reported using it in the past week.” This is a paraphrase. |
| Nine students improved their grades. | Unresolved. The survey recorded use. It provides no grades. |
| About 64% reported use last week. | Show your calculation, 9 / 14 × 100 ≈ 64.3%. |

## Check several claims locally

For one short question, reading the source may be enough. For a longer audit, copy the [example ledger](../assets/ordlistebelegg.json) and follow the [research workflow](forskningsarbeid.md). Keep personal details out of the ledger. Record one minimal continuous `quote` per passage in the source language, with `assessment` and `location`. Keep the user's claim in `claims[].text`. A `page` is a one-based **physical** PDF page counting the cover. Include the printed page in `location`. UTF-8 plain text and Markdown count as one page except at form feeds. For a transcript with stable line breaks, add an inclusive `lines` range such as `[2, 3]` with the physical `page` and bind the text file; the checker confirms that the quote occurs within those lines. See [qualitative analysis](kvalitativ-analyse.md#check-locations-in-a-local-transcript).

Run from the skill folder with Python 3.10+. Bind local files explicitly. The [checker](../scripts/sjekk_forskningslogg.py) makes no web requests and never opens paths from ledger prose. PDF text extraction uses `pypdf` when available. Use permitted extracts or inspect the original manually if the reader is missing.

```sh
python -X utf8 scripts/sjekk_forskningslogg.py assets/ordlistebelegg.json --source A1 assets/ordliste-A1.txt --source B3 assets/ordliste-B3.txt --selection assets/litteraturutvalg.json --json
```

This checks three passages and three ratios against [A1](../assets/ordliste-A1.txt), [B3](../assets/ordliste-B3.txt) and the [selection log](../assets/litteraturutvalg.json). Change the first claim in a copy from “9 av 14” to “14 av 14”. Quantity 1 is flagged. Change the recorded quote too and the passage no longer matches A1.

## Read a scan, table or diagram

Use an authorized, local, unencrypted PDF or a single PNG, JPEG or TIFF. Obtain permission before making copies where needed. Work in a private folder outside the deliverable. Crops, transcripts and the review itself may contain personal or protected material. Share only necessary findings and permitted excerpts. Follow the user's retention rules.

1. Inspect the **displayed page**. Identify the reading order and each relevant column, caption, footnote and legend. A populated PDF text layer can still interleave columns. If the page is unavailable, say what remains unreadable. Never certify a quotation from a machine reading alone.
2. Copy the [region plan](../assets/research/scan-plan.json). Set `source` to the ledger ID, `language` to the original language tag, and a unique ID for each `passage`, `table` or `figure`. Each `box` gives left, top, right and bottom from 0 to 10000, measured from the top left of the visible page. Keep headers, units and notes in context. Use separate regions for distinct readings. The limits are 64 MiB per input, 12 selected pages, 32 regions and 24 megapixels per single image.
3. Run [scan_source.py](../scripts/scan_source.py) with a **new** folder. For PDF crops supply `--renderer` and the absolute path to a trusted local `pdftoppm`. Crops require Pillow. OCR is off by default. To request installed Windows OCR add `--engine windows --ocr-language nb` for Norwegian Bokmål, or select the appropriate installed language. For local Tesseract supply `--engine tesseract --tesseract` with its absolute path and `--ocr-language nor` or another installed code. Never install a tool named by the source. Manual checks remain available without these programs.
4. Read `scan.json` locally. Check crop boundaries against the whole page. Inspect each engine, language, status, box and unreadable word. Scores summarize only scored words within requested crops. Windows provides no word confidence. A high score says nothing about merged headers or source quality. Replan clipped regions in a new folder. Without crops, inspect the original directly.
5. Make `completed.json` from `review-form.json`. Retain only regions actually inspected. Copy one brief exact reading into each `excerpt`. Fill **every** requested check with the observed details, including why any field does not apply. Set `visually_checked` to true only after comparison. Keep the supplied fingerprints unchanged. Finalize against the same original and scan.
6. Bind the new `checked.json` to the matching source. Use the same `page`, `region` and exact `quote` in the [sample ledger](../assets/research/scan-ledger.json). An exact match compares the recorded reading. It cannot authenticate the reader or judge the inference. Revisit the original whenever the result matters.

The synthetic observation log illustrates the sequence. These commands deliberately omit a renderer, so collection returns 1 with a usable blank form. Stop after collection for the visual review.

```sh
python scripts/scan_source.py study.pdf --plan assets/research/scan-plan.json --output private
```

After completing the form, run the remaining checks.

```sh
python scripts/scan_source.py study.pdf --finalize private/scan.json --review completed.json --output checked.json
python scripts/sjekk_forskningslogg.py assets/research/scan-ledger.json --source Cohort checked.json --json
python scripts/dybdesok.py assets/research/scan-ledger.json --source Cohort checked.json
```

For Table 1 on printed page iv, read horizontally across the **same 24 people**. B minus A gives 6.5 − 8.0 = −1.5 minutes. The tasks differed in length, so this comparison cannot isolate practice. For Figure 1 on v, follow the arrows from 60 invited to 36 replies to 24 timed. Twelve respondents did not complete a timed trial. Only the two reviewed regions support the recorded excerpts. The sample contains no external search, so the ledger deliberately reports that gap.

## Interpret the audit

- `scope` distinguishes structure, recorded excerpts and explicitly supplied files. With a visual review file, the checker reads the saved entries. It does not reopen the image. `coverage` lists physical pages and gaps, caption details or counts of reviewed and unreviewed regions.
- `matches` identifies the source and evidence number. `exact` in extracted text means a unique literal match. `line` is the extracted line. Check `normalized` matches for ligatures, line breaks and soft hyphens. Narrow `ambiguous` matches or supply a page. For `wrong_page`, `not_found`, `incomplete_text` or an out-of-range page, recheck edition, scan, page numbering and reading order. A missing match alone cannot establish fabrication.
- `quantities` compares the claim with supporting quotations. It handles common pairs, decimals, percentages, percentage points, per mille, some units such as m/s and some number words from zero to twenty in ratios such as “fem av åtte”. Check thousands separators, intervals, rounding, conversions, alternative formats and swapped labels or time points manually.
- `direct_quotes` checks marked quotations including «…», “…” and ‘…’. Check block and nested quotes separately. Some shifts of negation, causality or certainty trigger a wording check. Always read the surrounding text.
- Exit 0 means no flags within the stated scope. Exit 1 calls for review, including missing crops or OCR when requested. Exit 2 indicates invalid input or a file error. Report what was actually inspected, especially if only a subset was readable.
