# Academic Skill
>[!IMPORTANT]
>**THIS SKILL IS STILL BETA**
We are proud to announce this skill and have the opportunity to publish **Academic-Skill** publicly. Multiple tests have shown consistent results; for instance, both our humanizer and copywriting-style skills delivered great outcomes. We also tested the outputs of this skill using the AI detector GPTZero.


<img width="217" height="89" alt="image" src="https://github.com/user-attachments/assets/1b2c05f2-169c-423c-a1fc-713498d2abf2" />


[Les på norsk](README.nb.md) · [Installation and compatibility](docs/Compatibility.md) · [Validation results](docs/Validation.md)

Academic Skill supports academic work in Norwegian and English. Select `academic-skill` once and describe the task. It can turn a rubric into a plan, revise a draft in your voice, check what a source supports and turn the findings into a timed presentation. It follows the requested language and keeps quotations in their original language.

## Install in Codex

To install this checkout, run `npx skills add . --skill academic-skill -a codex --copy -y` from its root or pass its absolute path from another project. To install the version on GitHub's default branch, use Node.js and npm:

```sh
npx skills add https://github.com/vestbytuva-ops/Academic-Skill --skill academic-skill -a codex --copy -y
```

Add `-g` for a user installation across projects. Open a new Codex chat and select **Academic Skill** with `$academic-skill`. To install a local version before it reaches the default branch, replace the URL with the path to your checkout. For other clients, see the [platform guide](docs/Compatibility.md).

## Install in CLI clients

Use the same skill in Claude Code, Gemini CLI, OpenCode, Cursor, GitHub Copilot, Kimi Code CLI and other Agent Skills hosts. Select the clients you use. [Install commands and manual loading](docs/Compatibility.md#install-in-several-cli-clients)

## Install in Claude

Download the v4.6.0 ZIP that matches your upload option in Claude, then upload that file.

- **Skills → Upload a skill** · [academic-skill.zip](https://github.com/vestbytuva-ops/Academic-Skill/releases/download/v4.6.0/academic-skill.zip)
- **Plugins → Upload a plugin** · [academic-skill-claude-plugin.zip](https://github.com/vestbytuva-ops/Academic-Skill/releases/download/v4.6.0/academic-skill-claude-plugin.zip)

## What you can ask for

| Task | What the skill can do | Guidance |
| --- | --- | --- |
| Understand an assignment | Turn action verbs and marking criteria into concrete steps. | [Assignment and rubric](skills/academic-skill/references/oppgaveforstaelse.md) · [Norwegian schools](skills/academic-skill/references/norsk-skole.md) |
| Preserve your voice | Identify the choices in your own samples that you want to keep. | [Personal voice](skills/academic-skill/references/personlig-stemme.md) |
| Write an argument | Plan an essay or develop an argument and its counterargument. | [Academic writing](skills/academic-skill/references/skriving.md) · [English conventions](skills/academic-skill/references/english.md) |
| Copyedit | Improve clarity and flow while preserving meaning and uncertainty. | [Copyediting](skills/academic-skill/references/sprakvask.md) |
| Get feedback | Locate the strongest parts and priority revisions against the rubric. | [Critique](skills/academic-skill/references/kritikk.md) |
| Check sources | Compare each claim with a specific passage and distinguish unresolved claims. | [Research integrity](skills/academic-skill/references/kildekontroll.md) |
| Plan and review research | Track a literature search and each claim's evidence, then record peer-review and revision decisions. | [Research workflow and evidence ledger](skills/academic-skill/references/forskningsarbeid.md) |
| Learn a concept | Work through an example and try a task yourself. | [Learning](skills/academic-skill/references/laering-og-eksamen.md) |
| Prepare for an exam | Practise oral questions, flashcards or retrieval from your notes. | [Exam practice](skills/academic-skill/references/laering-og-eksamen.md) |
| Plan a presentation | Arrange evidence into slides, speaking notes and a time budget. | [Presentations](skills/academic-skill/references/presentasjoner.md) |
| Build a conference or defence deck | Create editable slides with claim titles, native charts, citations and speaker notes. | [Academic PowerPoint](skills/academic-skill/references/fagpresentasjon.md) |
| Design and animate a PowerPoint | Create an editable deck with click-controlled reveals and Morph between slides. | [PowerPoint design and animation](skills/academic-skill/references/powerpoint-design.md) |
| Work on a LaTeX manuscript | Edit a multi-file manuscript with BibTeX and compile a PDF using a local engine. | [LaTeX workflow and example](skills/academic-skill/references/latex-manuskript.md) |
| Write or simplify code | Derive values from existing data, keep adjustable rules in one place and check that the code still behaves as intended. | [Readable programming](skills/academic-skill/references/enkel-programmering.md) |
| Work with Office files | Check a spreadsheet range, organise a report or produce a file when tools allow. | [Office](skills/academic-skill/references/office-filer.md) |
| Report from a data table | Generate a Word document with an editable chart, an Excel workbook with formulas, or a print-ready PDF from the same observations. | [Report generator and example](skills/academic-skill/references/datarapporter.md) |
| Prepare a PDF or printed handout | Fit the layout to how readers will use it, from reading a report to writing on a worksheet. Check page breaks and grayscale legibility after export. | [PDF and print layout](skills/academic-skill/references/pdf-og-utskrift.md) |
| Read, draw or review a UML class diagram | Explain the members and relationships, check multiplicities in both directions, or generate an editable class diagram. | [UML class diagrams](skills/academic-skill/references/uml-notasjon.md) |
| Check a final draft | Catch changes in quotations, numbers, scope and assignment requirements. | [Final checks](skills/academic-skill/references/sluttkontroll.md) |

> Six of ten students preferred the glossary. Check whether my conclusion about all students follows, then plan a four-minute talk.

## PowerPoint design and animation

Use the same skill to develop the visual hierarchy, layout and pacing of a deck. The bundled Python 3.10+ tool adds editable Fade and Wipe effects to shapes and text. Set effects to start on click, together or in sequence. Use Morph to move or resize a shared object between slides. The tool saves a separate `.pptx` and includes a Fade fallback for viewers without Morph support. [Animation tool and example plan](skills/academic-skill/references/powerpoint-design.md#lag-en-redigerbar-powerpoint-fil)

> Use `$academic-skill` to make a five-slide PowerPoint from my notes. Use Morph to move the source image from an overview to a close-up, then reveal the labels on click.

## Readable code

Ask Academic Skill to write a small implementation or refactor an existing one. It uses the project's input, data and settings for values that can change, and keeps fixed rules easy to locate. For game code it also follows the project's engine conventions.

> Use `$academic-skill` to simplify the starting position in my Pygame project. Calculate it from the actual play area and check that it still works after I resize the window.

## Visual workflows

Select `$academic-skill` in Codex or `/academic-skill` in a standalone Claude Code install. Ask for a pixel icon, an editable draw.io diagram or UML in PlantUML or Mermaid. The standard installation and both Claude packages include the scripts and examples. [Visual workflow guide](skills/academic-skill/references/visuelle-arbeidsmater.md)

> Turn my methods notes into an editable draw.io flowchart with a branch for sources that need checking.

For UML class diagrams, Academic Skill checks visibility, operation signatures, abstraction and the difference between ordinary associations, aggregation and composition. The included Python tool validates a class model and exports it to PlantUML, Mermaid or editable draw.io. [Class diagram workflow and example](skills/academic-skill/references/uml-notasjon.md#generer-og-kontroller-diagrammet)

> Use `$academic-skill` to read this UML class diagram, check both multiplicities on each association, and draw a corrected version in draw.io.

You can also install each prototype separately. [Visual skills lab](labs/README.md)

## Game development

Use the same Academic Skill command to plan, build or test an original game. The skill reads guidance for the engine and task, from player movement, levels, graphics and sound to save systems, multiplayer and release builds. It covers 12 engines and frameworks, including Godot, Unity, Unreal Engine, Roblox and Phaser. [Game development guide](skills/academic-skill/references/spillutvikling/arbeidsflyt.md) · [Supported engines](skills/academic-skill/references/spillutvikling/motorer.md)

> Use Academic Skill to build one small platforming level in my Godot project. Use the project's existing input actions and check that I can restart after a fall.

## Build and validate

Build the ZIPs from the current source to include the research, academic slides and LaTeX workflows.

From the repository root, with Python 3.10 or newer:

```sh
python -m pip install -r requirements-dev.txt
python tools/build.py
python -m unittest discover -s tests
python tools/build.py --check
```

The builder uses Python's standard library. The test suite also checks YAML metadata and the plugin JSON schema. With Node.js/npm available, run `python tools/smoke_install.py` to exercise the installer.

For Claude's **Upload a skill**, select `academic-skill.zip`. For **Upload a plugin**, select `academic-skill-claude-plugin.zip`. Both are generated in `dist/`. The source tree is distributed without release ZIPs. [Packaging and release instructions](docs/Release.md)
