# Practise from notes and criteria

> Academic Skill, use only my notes and the marking criteria. Ask one question in Nynorsk, wait for my answer, then check my explanation. If I ask for a practice sheet, keep the key separate.

The [learning guide](../skills/academic-skill/references/laering-og-eksamen.md) explains how to write questions and check alternatives. The [sample plan](../skills/academic-skill/assets/research/practice.json) uses fictional evidence from the [route study](Slide-checks.md). The plan is for the author and contains the answers.

## How feedback changes with the answer

A student says “40%” when asked what fraction of respondents finished both tasks. That is a valid calculation for a different population. First ask, “Which group did you use as your denominator?” A response of “all 60 invitees” reveals the issue. Invite the student to retry before explaining the distinction.

| Item | What to check | Evidence |
| --- | --- | --- |
| R1 · recall | Identify who counts as a respondent. | Figure 1, page v |
| A1 · application | 24/36 = 2/3 of respondents. Accept an equivalent percentage with an explanation. 24/60 = 40% of invitees. | Figure 1, page v |
| A2 · application | B minus A gives −1.5 minutes. The average for B was 90 seconds lower. | Table 1, page iv |
| T1 · transfer | Can lighter packs explain a walking-time difference? Hold weight constant and assign practice at random. | Constructed walking case |
| U1 · unresolved | The two means do not identify how many individuals improved. Ask for a paired count or another authorized summary. | Table 1 and note, page iv |

## Reproduce the files

Run each command from [the skill folder](../skills/academic-skill) using Python 3.10 or later. Choose new local folders for output. The first command displays one prompt and exits. Hint and answer are separate actions. A model or teacher must check an actual response against the evidence.

```sh
python -B scripts/practice.py assets/research/practice.json --ask A1
python -B scripts/practice.py assets/research/practice.json --export worksheet
python -B scripts/practice.py assets/research/practice.json --export instructor --pdf --key --cards --template
```

- `worksheet/questions.md` is the editable learner sheet. A question-only PDF needs `--pdf` and ReportLab 4 with Vera fonts. When a glyph is missing, omit `--pdf` and print the Markdown in an editor with suitable font and script support.
- `instructor` includes the questions, a separate worked answer key in both formats, four answer-bearing cards per import file and a blank log. **Keep that directory private.** Only give learners the files they requested.
- Supply the content in the learner's language. The interactive prompt, hints and answers use that text directly. For sheets, the built-in heading sets cover English, Bokmål and Nynorsk. Supply a `labels` object with the 13 keys from [the exporter](../skills/academic-skill/scripts/practice_files.py) for other languages.
- IDs start with an ASCII letter or digit and can contain letters, digits, `.`, `_` and `-` up to 64 characters. Keep IDs stable for revisions to the same task. Pick new IDs for new questions. The checker catches repeated IDs and normalized duplicate questions. Review paraphrases, ambiguity and answer leakage by hand.

### Inspect an import before sharing

| Sample | How to preview |
| --- | --- |
| [Anki CSV](practice/anki.csv) | Download the raw UTF-8 file. Choose a note type with fields **ID**, **Front** and **Back** in that order. Use Front and Back for the visible card. Map column four to tags. Review duplicate handling before updating any existing notes. |
| [Quizlet TSV](practice/quizlet.tsv) | Use the raw text, with tabs between terms and definitions and new lines between cards. Choose the languages. Inspect the four rows and the sharing settings before saving. |

The Anki headers select comma separation and plain text. A key such as `Routes/A1` belongs in the first field. Anki owns its internal GUID. Quizlet receives that key in brackets at the end of the definition. There is no automatic update guarantee. The exporter flattens tabs and line breaks within a field, quotes CSV values and prefixes leading operators with an item ID. Recheck notation that depends on line breaks.

The [Anki manual](https://docs.ankiweb.net/manual/importing/text-files) and [Quizlet instructions](https://help.quizlet.com/hc/en-us/articles/360029977151-Creating-sets-by-importing-content) describe the formats. The tests parse the files locally. No account import or upload was performed. Avoid identifying details and only share material you have the right to use.

## Keep your own observations

Use a copy of the empty `attempts.json` from `--template` for your own pack. The [sample history](../skills/academic-skill/assets/research/attempts.json) illustrates five observations over two days. No profile is created during a quiz. The script never reads earlier sessions or submits results.

```sh
python -B scripts/practice.py assets/research/practice.json --review assets/research/attempts.json --as-of 2026-09-15 --output snapshot --spaced
```

Record the date, item, mode (`independent` or `helped`) and observed outcome (`correct`, `partial` or `retry`). For a partial result or retry, add an `observation` and a `next_check`. Keep records chronological, with no duplicate entries or dates after the chosen cut-off. A changed plan requires a new template. Recheck any prior observations before carrying them forward. Correct or delete false errors in your own copy and generate a new snapshot. Delete superseded copies when no longer needed.

| Output | Reading the sample |
| --- | --- |
| `progress.json` | R1 succeeded independently on both dates. A1 needed help. A2 was partial. T1 is unattempted. U1 cannot be assessed. |
| `errors.csv` | Two past errors identify the population and the signed unit. A later helped answer preserves the earlier observation. |
| `review.csv` with `--spaced` | Recheck A1 and try T1 on 15 September, revisit A2 on 16 September and R1 on 18 September. U1 has no due date. Check prerequisite tags before assigning a transfer task. |

One or more correct, independent attempts on a practice date count once. Any help, partial result or retry that day resets the run. Suggested delays after one, two, three and four or more consecutive successful practice dates are 1, 3, 7 and 14 days. Other attempts suggest a next-day check. These intervals are an editable planning example. They are neither validated estimates of retention nor grades. Consider longer delays for long-term goals. The Institute of Education Sciences practice guide discusses [spacing over weeks or months](https://ies.ed.gov/ncee/wwc/Docs/PracticeGuide/20072004.pdf#page=16) and [retrieval through quizzing](https://ies.ed.gov/ncee/wwc/Docs/PracticeGuide/20072004.pdf#page=32).
