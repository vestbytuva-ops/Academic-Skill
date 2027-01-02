# Installation and compatibility

[Overview](../README.md) · [Validation results](Validation.md) · [Client checks and answer quality](Outcomes.md)

The standard installation registers one skill called `academic-skill`. Describe the workflow in your request, for example “Quiz me from these notes” or “Help me test movement in this Godot game”. The skill reads the relevant files from its own directory. Pixel art, draw.io, UML and game development are available through the same command in Codex and Claude Code. [Visual workflow guide](../skills/academic-skill/references/visuelle-arbeidsmater.md) · [Game development guide](../skills/academic-skill/references/spillutvikling/arbeidsflyt.md)

| Client | Install or enable | Select it |
| --- | --- | --- |
| Codex | Install the directory for your project or user with the command below, or use the repository marketplace. | In a new chat, select `$academic-skill`. |
| ChatGPT file upload | Build the [upload packages](Release.md#build-the-uploads) and select `academic-skill-chatgpt-plugin.zip` under **New plugin**. | Select **Add plugin**, then choose Academic Skill. |
| ChatGPT Work | In a workspace offering GitHub plugin import, an administrator imports this repository through **Admin → Plugins**, then grants workspace access. Use the directory containing the root `plugin.json` as the plugin source. | Choose Academic Skill from the workspace's enabled plugins or skills. |
| Claude Code | Install the standalone skill with `-a claude-code`, or add the Claude marketplace below. | Use `/academic-skill` for the standalone install or `/academic-skill:academic-skill` for the namespaced plugin command. |
| Claude workspace | Build the release files and choose `academic-skill-claude-plugin.zip` in **Plugins → Upload a plugin**. | Enable the plugin for the intended workspace, then request Academic Skill. |
| Claude individual skill | Open the **Skills** area and choose **Upload a skill** with `academic-skill.zip`. | Enable Academic Skill and ask for the workflow. |
| Cursor | Use the same installer with `-a cursor`. | Choose the skill where offered or name it in an Agent request. |
| Gemini CLI | Use `-a gemini-cli` in a trusted project. | Check `/skills list` and ask to use `academic-skill`. |
| VS Code / GitHub Copilot | Use `-a github-copilot` in a client supporting Agent Skills. | In VS Code chat, choose the skill where offered or describe the task. |
| OpenCode | Use `-a opencode` in the target project. | Check `opencode debug skill` and ask for `academic-skill`. |
| Kimi Code CLI | Use `-a kimi-code-cli` in the target project. | Name `academic-skill` in the request. |
| Other Agent Skills hosts | Install the complete [academic-skill directory](../skills/academic-skill) in the host's documented skill location. | Follow the host's invocation convention. |

File creation, web access, plugin imports and account-level enablement depend on the client. The [validation record](Validation.md) identifies which checks actually ran. [Official GitHub import guide for ChatGPT Work](https://learn.chatgpt.com/docs/enterprise/plugin-management) · [Claude Code skills](https://code.claude.com/docs/en/skills) · [Claude.ai skills](https://support.claude.com/en/articles/12512180-use-skills-in-claude) · [Gemini CLI skills](https://geminicli.com/docs/cli/skills/)

## Use one skill for the whole task

Use **Academic-Skill** in a request, or select Academic Skill using your client's controls. The skill reads the guidance for the work you describe. It can combine several workflows when the task needs them.

| What you say | How the skill responds |
| --- | --- |
| “Academic-Skill” | Asks what you want to work on, or continues a clear task already underway. |
| “Academic-Skill, check these findings and plan my talk.” | Checks the evidence and uses the supported findings to plan the talk. |
| “Academic-Skill, help with my presentation.” | If the result is unclear, asks whether to work on the content and notes or the PowerPoint file. |
| “Academic-Skill, use only UML for this question.” | Uses the requested workflow and follows that choice for subsequent turns on the same task. |
| “Academic-Skill, suggest a workflow for this task so I can choose before you start.” | Suggests the best fit, explains what it would deliver and waits for your choice. |

Use the selector in the client table above when your client needs explicit activation. [Skill routing instructions](../skills/academic-skill/SKILL.md#choose-the-workflow)

## Language and curriculum

You can request feedback in one language on work in another. Your subject, programme, school system and assessment year determine the relevant criteria. You can also supply the complete rubric and restrict the work to it. For an unlisted system, use its official publication. In a client without internet access, share the relevant public section or an authorised excerpt.

The main workflow, general guides and visual-tool diagnostics use English. Historic Norwegian filenames and guide anchors remain stable; Udir-specific guidance, original-language examples and localized output remain available. The submission checker supports `--text en` and `--text nb`, or JSON without `--text`. The expression checker defaults to English diagnostics and supports `--text nb` for its former Bokmål messages. The agent should explain results in the requested language.

| Feature | What the host needs |
| --- | --- |
| [Curriculum selection](../skills/academic-skill/references/curriculum.md) | Read the bundled directory as text or run the local lookup. Current official sources require browsing or supplied material. |
| [Stable release check](../skills/academic-skill/references/updates.md) | A copy containing the helper, Python and access to the public GitHub API. Online checks can be disabled. Older copies need one manual upgrade. |
| [Devin](../skills/academic-skill/references/devin.md) | Any text client can draft a brief. The optional API path needs Python, network access and an authorised Devin organisation and token. Creating a session can incur charges. |
| Reports, academic slides and SVG plots | Select `nb`, `nn`, `en`, `en-GB`, `de`, `fr`, `es` or `pt-BR` in the plan. Supply your own translated content. |
| [Bibliography previews](../skills/academic-skill/references/referansestiler.md) | Pandoc with citeproc. These support the same language choices and `pt-PT`. Editable Word export also requires python-docx. |

For other languages, the [slide builder](../skills/academic-skill/references/fagpresentasjon.md) accepts complete label sets and right-to-left paragraph direction. [Practice sheets](Practice.md) use their own translated labels. Inspect script shaping and font coverage on the target device.

From `skills/academic-skill/`, try these offline examples. No API token is required.

~~~sh
python scripts/curriculum.py --system Norway
python scripts/curriculum.py --system Norway --programme IB
python scripts/curriculum.py --system Canada
python scripts/devin.py preview assets/devin.json --max-acu 2
~~~

The first command identifies Udir. The second selects IB. The third asks for a province or territory. The fourth prints a reviewable task with `sent` set to `false`. The directory supplies starting points. Verify the actual syllabus before citing requirements.

## Project or user installation

With Node.js/npm available, run in the target project:

```sh
npx skills add https://github.com/vestbytuva-ops/Academic-Skill --skill academic-skill -a codex --copy -y
npx skills list -a codex
```

For a user installation across projects, add `-g` to both commands. To install a local version, replace the GitHub URL with the path to the checkout. Repeat the same add command to update the installed copy from that checkout. An example from a sibling project is `npx skills add ../Academic-Skill --skill academic-skill -a codex --copy -y`. Adjust the directory name to match the checkout. [Installer command reference](https://github.com/vercel-labs/skills/blob/main/docs/commands.md)

## Install in several CLI clients

Choose the clients you use after `-a`. This installs the same skill and resources for each selected client.

```sh
npx skills add https://github.com/vestbytuva-ops/Academic-Skill --skill academic-skill -a codex claude-code gemini-cli opencode cursor github-copilot kimi-code-cli --copy -y
```

For other clients, see the [installer's agent IDs](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) and the [Agent Skills specification](https://agentskills.io/specification). In a CLI without automatic skill loading, start the task with “Read `skills/academic-skill/SKILL.md` in this checkout and follow the references for my request.” A host with text access can use the referenced workflow as written.

The new workflows run through the same `academic-skill` entry. Choose local file tools if you need an exported document.

| Task | Local tool | Text-only option |
| --- | --- | --- |
| Literature selection, evidence and citation checks | Python 3.10+ standard library for JSON checks. Optional Pandoc for conversion of Markdown, LaTeX and BibTeX. | Record decisions and compare identifiers and passages in a table. |
| Submission review | Python 3.10+ standard library for TXT, Markdown and DOCX. Searchable PDFs require `pypdf`. | Compare each criterion with a passage and identify any material you could not inspect. |
| Citation styles and Word bibliographies | Python 3.10+ for checks on CSL JSON. Pandoc with citeproc for Markdown input or previews. Word export also needs `python-docx` 1.2+. | Show a citation and reference for each source type and label any unresolved fields or local rules. |
| Quotations and figures in sources | UTF-8 text and Markdown work with standard Python 3.10+. PDF extraction uses `pypdf`. | Inspect the quoted words, units, table headings and surrounding lines in the original. |
| DOI metadata and notices | Python 3.10+ with local JSON files. Network access only for requested live checks. | Compare the byline, title and dates on the publication and read any notice. |
| Paired measurements and descriptive statistics | Python 3.10+ standard library and UTF-8 CSV | Show the denominator and calculate differences for complete pairs. |
| Interval plots | Python 3.10+ standard library for SVG. Use an SVG viewer to review the file. | Supply labelled estimates, bounds and a caption. |
| Interviews, reviewer replies and oral practice | No local script needed | Work from the supplied text and criteria. |
| [Practice files and observations](Practice.md) | Python 3.10+ for Markdown, CSV, TSV and JSON. ReportLab 4 with Vera for optional PDFs. | Ask one question and wait. Keep the answer key separate. |
| [Public scholarly searches](../skills/academic-skill/references/research-search.md#optional-public-index-searches) | Python 3.10+ for plans and replay. Authorized live requests also need HTTPS access to the selected provider. | Keep a search plan. Distinguish a replay from a new search. |
| [Selected PDF and image regions](../skills/academic-skill/references/kildebelegg.md) | Pillow for crops. A trusted local `pdftoppm` for PDF rendering. Optional installed Windows OCR language or Tesseract. | Inspect the original page and record what remains uncertain. |
| Web searches and source trails | Standard Python for drafts and local logs. A browser or appropriate database is required for live searches. | Record exact queries, source access, contrary evidence and open questions. |
| Timed video evidence | Standard Python for local UTF-8 WebVTT and basic numbered SubRip. | Cite the edition, time range and channel you actually checked. |
| Academic PowerPoint | Python 3.10+ with `python-pptx`, or the client's slide tools | Deliver slide text, sources and speaker notes |
| LaTeX manuscript and PDF | Python 3.10+ and Tectonic or Latexmk with pdfLaTeX | Deliver the source files and describe any unverified build step |

Run `python tools/smoke_install.py` to check project and user installations for the seven clients above. Add `--agents` followed by client IDs to test a subset. Installation checks confirm the files the installer writes. Use the client’s own skill list to check discovery.

## Inspect a deep research trail

Start [Academic Skill](../skills/academic-skill/SKILL.md) in the usual way and ask for deep research in your preferred language. The agent investigates with the available sources and tools. To restrict the work, say which files, databases or dates to use. The [guide](../skills/academic-skill/references/deep-research.md) also interprets `--continue`, `--compare` and `--domain` in a prompt. These are conversational shortcuts. There is no separate slash-command installation, third-party login or automatic notebook import.

To inspect the [worked answer](../skills/academic-skill/assets/research/notes-report.md), run the following from the skill directory with Python 3.10 or newer.

```sh
python -S scripts/dybdesok.py assets/research/notes-ledger.json
python -S scripts/dybdesok.py assets/research/notes-ledger.json --queries nb
```

| Result | What to check |
| --- | --- |
| `searches` and `rounds` | Eight rounds include 25 completed searches or lookups and one blocked attempt. Both ERIC queries ran. A Google Scholar citation check is still open. |
| `claims` | `Counts` records a conflict between two passages in one article. `Replication` records counterevidence. One result under `Pooled` has abstract access only. |
| `comparisons` | `Quiz` uses different units. `Reviews` shows six common study IDs and different timings. Inspect the underlying reports before interpreting those IDs. |
| `directions` under claim `Direction` | The original group means and the forest plot point in opposite directions for Morehead Experiment 2. The script flags the sign and leaves both numbers unchanged. |
| `next` and optional `drafts` | Check the disagreement first. Only explicit `public_terms` contribute subject matter to draft queries. `nb` and `en` control added terms. Review each draft before using it. |

Keep one private copy before editing a ledger. Compare it with a later copy using `python -S scripts/dybdesok.py current.json --previous earlier.json`. Keep all past attempts in order. `changes` identifies new runs, access blocks and claims and comparisons to revisit. Use `--selection` for a screening log and repeat `--source ID FILE` for each local file you want checked. Use `python` without `-S` if the chosen file reader needs an installed package.

These commands make no requests and do not update the input files. Exit 0 means diagnostics were produced, even if the evidence conflicts. Invalid input exits 2. A default successful report includes identifiers and evidence positions. Use neutral IDs and protect files, error logs and optional draft queries as working material.

### Three checks you can reproduce locally

Use a fresh local output path. Run from the skill folder. The second command saves an expanded ledger from recorded public responses. It sends no queries.

```sh
python -S scripts/sjekk_innlevering.py assets/reasoning/pilot-after.md --requirements assets/reasoning/pilot-after.json --previous assets/reasoning/pilot-before.md assets/reasoning/pilot-before.json --complete
python -S scripts/scholarly_search.py assets/research/index-trial.json --ledger assets/research/notes-ledger.json --output ../replayed.json --replay-series
python -S scripts/practice.py assets/research/practice.json --ask A1
```

The [draft review](../skills/academic-skill/references/high-achievement.md) checks locations and changes in the supplied judgments. The [index replay](../skills/academic-skill/assets/research/notes-report.md#reproducible-index-follow-up-31-december-2026) adds 14 leads for inspection. The [practice prompt](Practice.md) asks one question and reveals no solution.

## Follow the research examples offline

Run from the installed skill directory (or `skills/academic-skill/`). Python 3.10+ is enough for these checks. No platform credentials are involved. The public study ledger records earlier human-readable observations. The seminar tracks are fictional.

```sh
python -S scripts/sokeplan.py assets/research/plan.json
python -S scripts/sjekk_forskningslogg.py assets/research/web-ledger.json --json
python -S scripts/videotekst.py assets/research/seminar.srt --find "We did not measure grades."
python -S scripts/videotekst.py assets/research/seminar.vtt --compare assets/research/seminar-edited.vtt
python -S scripts/sjekk_forskningslogg.py assets/research/video-ledger.json --source V1 assets/research/seminar.vtt --json
```

| Command | Expected result | Exit |
| --- | --- | ---: |
| Search planner | Unsent drafts for Google Search, Google Scholar and PubMed | 0 |
| Web ledger | Four searches, a dataset lookup and a planned query. Shared origins and incompatible evidence need review. | 1 |
| English caption lookup | Two candidate intervals | 1 |
| Compare Norwegian tracks | Two usable anchors differ by 1,000 and 3,000 ms respectively | 1 |
| Video ledger with the local file | Two exact text matches within their time windows | 0 |

Run the commands separately if your shell stops at a review result. An invalid input or read failure exits 2. The [search guide](../skills/academic-skill/references/research-search.md) and [video guide](../skills/academic-skill/references/video-research.md) explain what remains to be checked against the originals. Keep logs private when they contain sensitive details.

To continue into PowerPoint, use the [editable example](../skills/academic-skill/assets/research/evidence-talk.json). Install `python-pptx` in your project environment. Choose new output paths.

```sh
python scripts/lag_fagpresentasjon.py assets/research/evidence-talk.json talk.pptx --motion morph
python -S scripts/animate_powerpoint.py inspect talk.pptx
python scripts/lag_fagpresentasjon.py assets/research/evidence-talk.json handout.pptx
```

Expect six slides and a native transition into slide 3 in `talk.pptx`. For explicit Fade use `--motion fade`. The default handout is static. The [rendering test and limitations](Morph.md) distinguish file inspection from observed playback. For editable tables, diagrams and timelines see the [nine-slide example and saved PowerPoint checks](Slide-checks.md).

## Try the research commands locally

Run these examples from `skills/academic-skill/` in a checkout or from the installed skill directory. Replace the output path with a new filename in your own working directory. The examples use fictional data. None of the commands contacts a database.

~~~sh
python -X utf8 scripts/sjekk_litteraturutvalg.py assets/litteraturutvalg.json
python -X utf8 scripts/sjekk_forskningslogg.py assets/ordlistebelegg.json --selection assets/litteraturutvalg.json --source A1 assets/ordliste-A1.txt --source B3 assets/ordliste-B3.txt --json
python -X utf8 scripts/sjekk_doi.py assets/doi/kilder.json --id A --crossref assets/doi/crossref.json --openalex assets/doi/openalex.json
python -X utf8 scripts/beskriv_data.py assets/maalinger.csv --delimiter semicolon --decimal , --id enhet --paired før etter
python scripts/lag_intervallfigur.py assets/intervallfigur.json ../intervals.svg
~~~

- **Screening.** Seven records yield two included reports from one study. See the [worked example](../skills/academic-skill/references/litteraturmatrise.md) for the limits of comparison.
- **Quotations.** Both claims share a total of three passages and three count comparisons. The supplied files give three exact matches. Changing only the first claim to “14 av 14” in a copy flags the first quantity. Removing both `--source` options checks the log alone. Older logs without `quote` fields receive structural checks only.
- **DOI.** Record A matches both local sources. Remove `--id A` to see all three records and the intentional exit code 1. B has a title mismatch and retraction signals. C is the notice about B. The [DOI guide](../skills/academic-skill/references/doi-kontroll.md) explains the direction of the links.
- **Paired change.** Four of six rows have both values. The mean change is +0.5 points. Add `--by gruppe` to split the results by group. Group names and aggregate statistics appear in the output. Use non-identifying labels.
- **Figure.** The plot uses a separate set of supplied estimates and intervals. Its four markers and eight bounds should match the plan. The script does not infer confidence intervals from the CSV.

For your own data, export each search separately as CSL JSON. Prepare a plan with the question, criteria, executed searches and an empty `records` list as shown in the [selection guide](../skills/academic-skill/references/litteraturutvalg.md). Substitute your search IDs and actual paths in these examples.

~~~sh
python -X utf8 scripts/klargjor_utvalg.py plan.json --export A a.json --export B b.json --output selection.json
python -X utf8 scripts/sjekk_referanser.py references.json --document manuscript.json
~~~

The importer keeps every exported record pending and flags matching DOIs for review. The second command checks a CSL JSON reference list against a [Pandoc JSON document](../skills/academic-skill/references/referanseliste.md) prepared before citation processing. Omit `--document` to check the list alone. Neither command establishes that an article supports a claim.

For a PDF, install `pypdf` in your Python environment and supply `--source ID path/to/file.pdf` for each source. Enter the printed number in `location` and optionally set `page` to the physical position starting at 1, including the cover. Inspect `coverage`, normalized matches and ambiguous passages visually. For a scanned page, use the separate, opt-in [region check](../skills/academic-skill/references/kildebelegg.md). Only manually checked readings can support a claim. See the [Windows trial](Validation.md#visual-evidence-trial-31-december-2026).

For a private bibliography, start with `python -X utf8 scripts/sjekk_doi.py references.json --id Study1`, using the relevant ID from your file. Review `unique_dois` locally. Only when the user requests live lookups, add `--online crossref`, `--online openalex` or both. Each selected registry receives the selected DOIs. Omitting `--id` selects the whole file. The report keeps each registry's findings separate. Check the publisher's notice before drawing conclusions about an article's status.

The `sjekk_` commands shown here return 0 for a completed check without review items, 1 for items needing review and 2 for invalid input. The importer, CSV tool and figure generator return 0 on success or 2 on input or file errors. In particular, inspect `export_gaps` even after a successful import.

## Review a submission and export references

These examples use fictional material in the development checkout. Run the commands separately from `skills/academic-skill/`. The first command intentionally returns 1 to draw attention to the draft. The second returns 0.

~~~sh
python -X utf8 scripts/sjekk_innlevering.py assets/innlevering/utkast.md --requirements assets/innlevering/krav.json --complete --text en
python -X utf8 scripts/sjekk_innlevering.py assets/innlevering/revidert.md --requirements assets/innlevering/krav.json --complete --text en
~~~

The [requirements](../skills/academic-skill/assets/innlevering/krav.json) exclude headings, tables and the sources section. The 55-word draft falls 25 words short and mentions Table 2 above the caption for Table 1. In the 94-word revision the numbers agree. Read the conclusion against the source excerpts as a separate step. A correct word count cannot tell you whether the interpretation is sound.

For your own [submission](../skills/academic-skill/references/innleveringskontroll.md), give the script a path and supply only the rules that apply. Omit `--complete` for excerpts and `--text en` for JSON. Add `--cross-references` to compare simple numbered captions and mentions without a requirements file. Use `--anonymous` to flag selected identifiers and author fields without printing their values. Before you submit, check names, revision history and attachments in the final file.

Use the following [citation example](../skills/academic-skill/references/referansestiler.md) to move from a field check to a preview and a new file. Choose a writable, unused path for the Word export.

~~~sh
python -X utf8 scripts/sjekk_referanser.py assets/referansestil/kilder.json --style apa7
python -X utf8 scripts/sjekk_referanser.py assets/referansestil/kilder.json --markdown assets/referansestil/manus.md --style ieee --preview --language en
python -X utf8 scripts/sjekk_referanser.py assets/referansestil/kilder.json --markdown assets/referansestil/manus.md --style apa7 --language en --bibliography-out references.docx
~~~

- The first command works without Pandoc. Review `style_checks` and `similar_citations`. The list alone can only illustrate citation order.
- In the manuscript the four IEEE references read [1], [2], [3] and [1]. Switch to `vancouver` for the NLM citation-sequence variant. The same article appears twice and has a single entry. Check page locators manually, especially in Vancouver.
- In APA 7 and the bundled Cite Them Right `harvard` variant, the book cited first is Berg (2024b). The other title sorts ahead of it in the bibliography. Confirm the required Harvard edition against the course guide.
- Preview languages are `nb` (default), `nn`, `en` and `en-GB`. A preview can show names, titles, links and citation prefixes or suffixes. The scripts use local files and make no registry calls.
- Word export includes the preview and creates editable paragraphs. It leaves the manuscript and citation manager fields untouched. Read `review` even when `bibliography_written` is true. Missing or duplicate keys block export. Check manually entered citations and confirm the wording of quotations in the sources.

## Marketplace installation

For Codex clients with marketplace support:

```sh
codex plugin marketplace add vestbytuva-ops/Academic-Skill
codex plugin add academic-skill@academic-tools
codex plugin list --marketplace academic-tools --json
```

For Claude Code, use `/plugin marketplace add vestbytuva-ops/Academic-Skill` and then `/plugin install academic-skill@academic-tools`. Choose one installation method per client and scope to avoid duplicate registrations.

## Moving from version 3

Installing version 4 registers the integrated entry. Project- or user-level copies of version 3 installed independently may still appear. Inspect their source, path and scope with the client's skill manager or `npx skills list -a codex` (append `-g` for the user scope).

If you want to retire an old shortcut, first confirm that it came from this repository and save any local edits. For a confirmed version 3 installer copy, for example, use `npx skills remove exam-preparation -a codex` in the same scope. Repeat only for the specific obsolete names you intend to remove. Other skills, including `academic-skill-personlig`, are separate installations. A marketplace installation is updated in that marketplace.

## If the skill or upload is missing

- Check that the host sees `academic-skill/SKILL.md` in its configured skill root. Restart the chat or refresh its skill list after installation.
- If the upload rejects `Academic-Skill-main.zip` or a numbered copy, use the built ZIP for the upload screen. [Building and checking the archive layouts](Release.md#build-the-uploads)
- For “Zip cannot contain nested zip files”, remove the selected upload and choose the built Claude plugin ZIP. Windows includes ignored `dist/` files when it compresses a folder. A Git source archive contains only committed source files.
