<p align="center">
  <img src="assets/icon.png" alt="" width="88" />
</p>

<h1 align="center">Academic Skill</h1>

<p align="center">
  Study in your language. Check work against the criteria for your course.<br />
  Research, write and create editable academic files from one skill.
</p>

<p align="center">
  <a href="#install">Install</a> · <a href="#try-it">Try it</a> ·
  <a href="#choose-the-right-curriculum">Curricula</a> · <a href="#use-devin-for-a-coding-task">Devin</a> ·
  <a href="https://github.com/vestbytuva-ops/Academic-Skill/releases/latest">Latest release</a> ·
  <a href="README.nb.md">Norsk bokmål</a>
</p>

**Academic Skill** is an Agent Skill for students and researchers. Use it to trace a claim to its source, practise from your notes, build a PowerPoint with an editable chart, or compile a LaTeX manuscript. The project is in beta. [Website](https://academic-skill.netlify.app) · [Changelog](CHANGELOG.md)

## Install

**5.0.0 is in development.** The release links below serve the latest published version. To try the features on this page before release, [build both ZIPs](#build-and-validate) from this revision or install from the local checkout with `npx skills add . --skill academic-skill -a codex --copy -y`.

For **Upload a skill**, choose [academic-skill.zip](https://github.com/vestbytuva-ops/Academic-Skill/releases/latest/download/academic-skill.zip).

From your project folder with Node.js and npm:

~~~sh
npx skills add https://github.com/vestbytuva-ops/Academic-Skill --skill academic-skill -a codex --copy -y
~~~

Open a new Codex session and select `$academic-skill`. Add `-g` to install for your user account, or run the same command again to update a copied installation.

<details>
<summary>Claude Code, Gemini CLI, OpenCode and other CLI clients</summary>

Replace `codex` after `-a` with the clients you use, such as `claude-code`, `gemini-cli`, `opencode`, `cursor`, `github-copilot` or `kimi-code-cli`. In a Claude Code standalone install, use `/academic-skill`. [Client commands and manual loading](docs/Compatibility.md#install-in-several-cli-clients)

</details>

<details>
<summary>Claude workspace plugin</summary>

In **Plugins → Upload a plugin**, choose [academic-skill-claude-plugin.zip](https://github.com/vestbytuva-ops/Academic-Skill/releases/latest/download/academic-skill-claude-plugin.zip).

</details>

<details>
<summary>ChatGPT Work and marketplace installs</summary>

Use the repository's root manifest for GitHub import where your ChatGPT Work workspace supports it. Claude Code and Codex also support the `academic-tools` marketplace. [Marketplace and workspace setup](docs/Compatibility.md)

</details>

### Update notices

Starting with 5.0.0, clients with Python and permitted internet access can give a short notice when a newer stable release exists. Older copies need one manual update to gain this feature. The check runs when the skill is used, at most once per conversation, and caches a successful lookup for 24 hours. It sends no coursework or location, and it never installs anything. Set `ACADEMIC_SKILL_NO_UPDATE_CHECK=1` to opt out. [How it works and how to check manually](skills/academic-skill/references/updates.md)

## Try it

Once the skill is available in your client, start with **Academic-Skill**. Include a task and the agent picks the relevant workflows. With the name alone, it asks what you want to work on. If the choice affects the result, it asks one short question. You can also choose the workflow yourself. [How workflow selection works](docs/Compatibility.md#use-one-skill-for-the-whole-task)

### Choose the right curriculum

> Please answer in English. I’m reviewing a Year 10 Norwegian assignment from spring 2026. My teacher asked me to compare two poems. Which Udir aim applied then, and what does my paragraph still need?

The skill uses the course, level, subject and school year you give it. A location you have already shared can help identify the system. Your programme takes priority. For example, a student in Oslo taking IB Biology needs the IB guide. If a detail changes the outcome, the skill can ask which province, board or programme applies. No address is needed.

| When you ask about | Where the skill starts |
| --- | --- |
| A national course in Norway | [Udir](skills/academic-skill/references/norsk-skole.md), with the subject code, pathway and dates checked |
| A Canadian course | The relevant province or territory, then the grade or course code |
| A GCSE or IB assessment | The board or programme, syllabus, assessment session and component |
| A university assignment | The module handbook, lecturer’s rubric and institutional rules |

The [directory](skills/academic-skill/assets/curriculum.json) includes 26 official starting points. For other systems, the skill can look for the relevant authority. It checks the actual publication before citing a requirement, connects each criterion to your work and flags what it could not verify. Offline, it can work from your rubric. [Curriculum guide](skills/academic-skill/references/curriculum.md)

### Use Devin for a coding task

> Prepare a Devin task to test the complete-pair calculation using synthetic data. Show me the brief without sending it.

Previewing a brief works offline without a token. To start a potentially billable session, review the repository, revision, task, checks and ACU limit first. The optional API integration uses `DEVIN_ORG_ID` and a secret `DEVIN_API_KEY` in the host environment. It can also check a session’s status. Keep student work and credentials out of the brief. [Example, setup and approval steps](skills/academic-skill/references/devin.md)

### More examples

> Check “9 of 14 students got better grades” against the bundled report A1. What did the students report? Suggest a sentence the source supports.

> Use only the local DOI example to check B and C. Which record is the paper and which is the retraction notice?

> Two papers report on the same cohort. Compare the findings in a matrix with source locations and explain what attrition means for the comparison.

> Use the bundled `maalinger.csv` to show why the average change per participant differs from the difference between column means.

> Turn my findings into a six-slide PowerPoint with an editable chart, citations and speaker notes.

> Read my class diagram, check multiplicity at both ends and export the corrected model to draw.io.

> Academic-Skill, use only UML to explain this relationship.

[![An academic slide with an editable chart alongside a compiled LaTeX manuscript](assets/readme/workflows.webp)](assets/readme/workflows.webp)

The preview uses the bundled [PowerPoint plan](skills/academic-skill/assets/fagpresentasjon.json) and [LaTeX manuscript](skills/academic-skill/assets/latex/manuskript.tex). Both use fictional observations.

## What you can do

| Work | Use Academic Skill to |
| --- | --- |
| Study and write | Break down a rubric, practise one question at a time, and revise text while preserving your meaning and voice. [Learning and exams](skills/academic-skill/references/laering-og-eksamen.md) · [Writing](skills/academic-skill/references/skriving.md) |
| Screen and compare studies | Import Zotero CSL JSON, reconcile records, reports and studies, and explore conflicting findings. [Selection](skills/academic-skill/references/litteraturutvalg.md) · [Evidence matrix](skills/academic-skill/references/litteraturmatrise.md) |
| Analyse data | Inspect missing responses, calculate within-person changes or trace a theme back to interview excerpts. [Quantitative analysis](skills/academic-skill/references/kvantitativ-analyse.md) · [Qualitative analysis](skills/academic-skill/references/kvalitativ-analyse.md) |
| Check a manuscript | Compare citation keys, flag duplicate DOIs, track claims to specific passages and respond to reviewers. [References](skills/academic-skill/references/referanseliste.md) · [Evidence ledger](skills/academic-skill/references/forskningsarbeid.md) · [Reviewer response](skills/academic-skill/references/fagfellesvar.md) · [Final checks](skills/academic-skill/references/sluttkontroll.md) |
| Present | Build editable PowerPoint slides with charts, citations and notes. Add click-driven Fade and Wipe or use Morph to move a shared object. [Academic slides](skills/academic-skill/references/fagpresentasjon.md) · [Animation](skills/academic-skill/references/powerpoint-design.md) |
| Build documents | Generate Word, Excel and PDF reports from one data table, or compile a local LaTeX manuscript with BibTeX. [Data reports](skills/academic-skill/references/datarapporter.md) · [Print layout](skills/academic-skill/references/pdf-og-utskrift.md) · [LaTeX](skills/academic-skill/references/latex-manuskript.md) |
| Draw and model | Create pixel art, edit draw.io diagrams, and validate UML class relationships for PlantUML, Mermaid or draw.io. [Visual tools](skills/academic-skill/references/visuelle-arbeidsmater.md) · [UML](skills/academic-skill/references/uml-notasjon.md) |
| Code and build games | Simplify hardcoded values, produce a playable prototype and test a mechanic in a framework such as Pygame or Godot. [Readable code](skills/academic-skill/references/enkel-programmering.md) · [Game development](skills/academic-skill/references/spillutvikling/arbeidsflyt.md) |

The same [skill entry](skills/academic-skill/SKILL.md) reads the references for each task. The [client guide](docs/Compatibility.md) lists file-export requirements and options for text-only clients.

## Try the source checks offline

In [report A1](skills/academic-skill/assets/ordliste-A1.txt), 9 of 14 students said they had used the glossary in the past week. The excerpt says nothing about grades. The [passage check](skills/academic-skill/references/kildebelegg.md) can flag a change from 9 of 14 to 14 of 14. A reader still needs to check what was measured. With a searchable PDF you can also locate a quotation by physical page.

In the [DOI example](skills/academic-skill/references/doi-kontroll.md), B has a title mismatch and C is the notice about B. Try both checks with the [local commands](docs/Compatibility.md#try-the-research-commands-locally). Live Crossref and OpenAlex lookups require an explicit request.

## Review a submission and its references

Select the bibliography language separately from the citation style. [Nine locales](skills/academic-skill/references/referansestiler.md) are available, including French, German, Spanish and Portuguese. A Word bibliography can use A4 or Letter regardless of the language.

> Compare the draft and revision in `assets/innlevering` against the same requirements. Did four students really stop using the glossary?

The [submission check](skills/academic-skill/references/innleveringskontroll.md) counts 55 words in the draft and 94 in the revision. The draft points to the wrong table. The more important issue takes a reader to spot. Only eight of the original fourteen answered the follow-up. The totals cannot tell us which students changed their habits.

> Use the Markdown and CSL JSON files in `assets/referansestil`. Show me why 2024b comes before 2024a in the text and save the APA 7 references as a new Word file.

Try [APA 7, Cite Them Right Harvard, IEEE or Vancouver](skills/academic-skill/references/referansestiler.md). The [local examples](docs/Compatibility.md#review-a-submission-and-export-references) cover checking a draft, previewing citations and exporting an editable bibliography. Both packages include four styles from [Citation Style Language](https://citationstyles.org/) under [CC BY-SA 3.0](skills/academic-skill/assets/csl/ATTRIBUTION.md).

## From estimates to a figure

> Plot the differences between groups in an editable figure. Include the interval bounds and a short text alternative.

[![Fictional reading score differences. The largest estimate is 1.8 points at eight weeks with a 95% confidence interval from 0.9 to 3.4.](assets/readme/intervallfigur.svg)](assets/readme/intervallfigur.svg)

This Norwegian example uses [fictional estimates and interval bounds](skills/academic-skill/assets/intervallfigur.json). Set `language` to `en` and supply English labels for an English plot. [Build and check an editable SVG](skills/academic-skill/references/forskningsfigurer.md)

## Build and validate

From a source checkout with Python 3.10 or newer:

~~~sh
python -m pip install -r requirements-dev.txt
python tools/build.py
python -m unittest discover -s tests
python tools/build.py --check
~~~

The two upload ZIPs appear in `dist/`. Run `python tools/smoke_install.py` to test project and user installation for seven CLI clients. [Release packages](docs/Release.md) · [Validation record](docs/Validation.md) · [Source credits](docs/Kilderegister.md)
