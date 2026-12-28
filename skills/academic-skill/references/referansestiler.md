# From citations to a reference list

Use the assignment, institution or publisher's guide to identify the exact style, edition, citation language and layout. Follow its examples where they differ from a bundled style. If a variant is unclear, label the preview provisional and identify the missing rule. [Check the keys](referanseliste.md) first. Compare a citation and a complete entry for each source type with the required examples. To assess a claim, also [read the relevant passage](kildebelegg.md).

## Choose the style and language separately

| Style | Fictional example | What to check |
| --- | --- | --- |
| `apa7` · APA 7 | (Solheim & Li, 2025) or Solheim and Li (2025) | Locate direct quotations by page or another suitable locator. For three or more authors, check whether shortening to the first author and “et al.” creates ambiguity. |
| `harvard` · Cite Them Right Harvard | (Solheim and Li, 2025) in English | Check the local variant, punctuation, author lists and access dates. The [bundled file](../assets/csl/harvard-cite-them-right.csl) names the 12th edition in the title and the 11th in the summary. Verify the required edition against its examples. |
| `ieee` · IEEE | See the results [1]. | Number by first citation and reuse that number. Check bracket groups, journal abbreviations and placement before punctuation. |
| `vancouver` · NLM citation sequence | See the results (1). | Check the journal's numbering convention, abbreviations, pages and first mentions in tables and captions. The renderer can omit citation suffixes such as page locators. |

Pass `--language` explicitly for the requested bibliography language. A French-language assignment at a Norwegian institution can call for `--language fr` alongside the institution's own style and page requirements. Keep original source titles, names and quotations. The locale controls generated terms, some dates and punctuation, the Word heading and the default proofing language. The CSL style can prescribe specific forms regardless of locale.

| Language | Accepted values for `--language` |
| --- | --- |
| English | `en` or `en-US` for US English, `en-GB` for British English |
| Norwegian | `nb` or `nb-NO` for Bokmål, `nn` or `nn-NO` for Nynorsk |
| Spanish | `es` or `es-ES` |
| French | `fr` or `fr-FR` |
| German | `de` or `de-DE` |
| Portuguese | `pt-BR` for Brazil, `pt-PT` for Portugal |

Omitting the option preserves the older CLI default of Bokmål. For other languages or regional conventions, check keys and fields without rendering, then follow the requested guide manually. Use a nearby variant only with the user's agreement. When Word page size matters, pass `--paper-size a4` or `--paper-size letter` independently. The compatibility defaults are Letter for `en-US` and A4 elsewhere.

## Try the local example

Run the [reference checker](../scripts/sjekk_referanser.py) from the skill directory with Python 3.10 or newer. The [manuscript](../assets/referansestil/manus.md), [CSL list](../assets/referansestil/kilder.json) and DOI are fictional. The first command needs only Python. The other two require Pandoc with citeproc. Word export also requires `python-docx` 1.2 or newer and a new filename.

~~~sh
python -X utf8 scripts/sjekk_referanser.py assets/referansestil/kilder.json --style apa7
python -X utf8 scripts/sjekk_referanser.py assets/referansestil/kilder.json --markdown assets/referansestil/manus.md --style ieee --preview --language en
python -X utf8 scripts/sjekk_referanser.py assets/referansestil/kilder.json --markdown assets/referansestil/manus.md --style harvard --language fr --paper-size letter --bibliography-out references.docx
~~~

The manuscript cites the article `follow`, the books `using` and `design`, then `follow` again. IEEE gives [1], [2], [3], [1]. Vancouver gives (1), (2), (3), (1). Both lists begin with the article. APA 7 and the bundled Harvard style sort *Designing a reading study* (2024a) ahead of *Using a glossary* (2024b), so the first book citation is (Berg, 2024b). French Harvard renders the article citation as (Solheim et Li, 2025) and uses the heading *Références*.

## Review the result

- Export the selected records as CSL JSON. Use `--markdown` for Pandoc citations such as `[@follow, p. 14]`, or `--document manuscript.json` for Pandoc JSON before citeproc. Check plain-text citations and any sections missing from the export separately.
- Read `sequence.basis`. A manuscript supplies groups in metadata and then body blocks. Without it, `example_list_order` illustrates export order only. Missing or duplicate keys give `unresolved` and block rendering. Recheck numbering and year suffixes after moves, including notes and captions.
- Inspect `style_checks` and `similar_citations`. Compare full author lists and dates before merging records. Leave missing dates, DOIs and page numbers open for review.
- Inspect `preview.locale`, each rendered citation and the sorted bibliography. Reopen the Word file when `bibliography_written` is true. Check hanging indents, italics, links and line breaks. The exported entries are editable paragraphs without live Zotero fields. Preserve the existing fields in the [Word manuscript](office-filer.md).
- Always read `review`. Exit code 0 means the selected checks raised no issues. Code 1 means review is needed even if the file was written. Code 2 indicates invalid input, missing software or a processing error.

The checker works locally. Share only necessary output because keys, titles, names, links and citation text can identify people. The four [Citation Style Language](https://citationstyles.org/) files are distributed under [CC BY-SA 3.0](../assets/csl/ATTRIBUTION.md).
