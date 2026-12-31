# Norwegian primary and secondary education

Use this guidance for courses following Norway's national curriculum in any response language. For other programmes taught in Norway, use the [governing course criteria](curriculum.md). If the user requests a review based only on the attachment, stay within it.

## Match the subject and assessment

1. Check the subject, year group, pathway and date of the assignment. Find the relevant subject in [Udir’s curriculum directory](https://www.udir.no/laring-og-trivsel/lareplanverket/). Verify the curriculum code and **Gyldighet og innføring** (validity and implementation) before citing an aim.
2. Select **Kompetansemål og vurdering** for that level and pathway. For example, [English after Year 10, ENG01-06](https://www.udir.no/lk20/eng01-06/kompetansemaal-og-vurdering/kv1033) applies from August 2026. For a pupil's talk to younger children, identify a technical term and suggest a way to explain it to that audience. The example is a teaching suggestion.
3. Distinguish national competence aims, guidance for final assessment (*standpunkt*) and the teacher’s criteria for this task. Link to the exact aim used. Check the code on supporting materials too. [Udir’s indicative descriptors for Norwegian](https://www.udir.no/laring-og-trivsel/lareplanverket/kjennetegn/kjennetegn-pa-maloppnaelse--norsk/) refer to NOR01-06 at the time of writing. Do not apply them automatically to later versions.
4. Show how a passage addresses a requirement and offer one concrete improvement. A single assignment gives limited evidence about overall achievement. Avoid promising a grade or treating a classroom scoring grid as a national scale.

## Find the exact section

Use this optional [offline index](../assets/udir.json) when the Norwegian curriculum applies. A result is a candidate link. Open the validity and assessment pages, verify their headings and read the relevant goal and assessment text before attributing a requirement. In a source-limited task use the provided extract and say which version details remain unverified. Never search with a learner's name, marks or draft.

```sh
python -B scripts/curriculum.py --system Norge --subject norsk --stage vg3-pb --date 2026-09-01
python -B scripts/curriculum.py --system Norge --subject informasjonsteknologi --stage it2 --date 2026-09-01
python -B scripts/curriculum.py --system Norge --programme LK20S
```

The snapshot covers Norwegian, English, mathematics (Years 1–10), science, social studies and information technology. Use the Norwegian subject name or exact curriculum code. The date is the assignment date. A `stage` is the assessment endpoint. For work in Year 8 towards a Year 10 target, name the endpoint and select an age-appropriate step. Use `vg3-sf` for general studies and `vg3-pb` for supplementary studies. In science specify the vocational pathway, e.g. `vg1-im` for information technology and media production. Leave the stage out to see the indexed choices. Follow the directory for unlisted subjects or dates. Check [parallel Sami curricula](https://www.udir.no/laring-og-trivsel/lareplanverket/kunnskapsloftet-samisk/) separately.

## Connect a goal to a learner's next step

Read the subject's core elements to identify the disciplinary idea behind a task. Check the [five basic skills](https://www.udir.no/lk20/overordnet-del/prinsipper-for-laring-utvikling-og-danning/grunnleggende-ferdigheter/) in that subject. Use the relevant ones. Include a [cross-curricular theme](https://www.udir.no/lk20/overordnet-del/prinsipper-for-laring-utvikling-og-danning/tverrfaglige-temaer/) when the subject plan and task give it a real role. Separate the official goal, the teacher's task constraints and the suggested exercise.

For an [IT2 task](https://www.udir.no/lk20/inf01-03/kompetansemaal-og-vurdering/kv978), a pupil presents a working search function. The target concerns testing strategies. Ask which input could disprove the claim that it always returns the first match. A test with a duplicate, expected index, actual index and explanation is evidence of a strategy. An instructor's requirement to use Python belongs to the brief. A possible follow-up is a live explanation of why an empty list matters.

| Skill when relevant | Example of observable work |
| --- | --- |
| Reading | Identify which group the caption refers to and which observations were excluded. |
| Writing | Qualify a conclusion so that its scope matches the data. |
| Numeracy | Recalculate a proportion and explain the denominator and rounding. |
| Oral communication | Answer a counterargument and clarify the reasoning for the audience. |
| Digital competence | Trace a plotted value to a source cell and explain a privacy choice. |

For vocational learning, anchor the check in an authentic operation and the programme's own standards. For university work use the actual course description, learning outcomes, syllabus and local assessment criteria. A bachelor's implementation might require a justified design and tests. A master's replication may require sensitivity checks. A doctorate can require a defensible original contribution. Check which of these the programme actually asks for.

## Norwegian as a subject

Check the [version history](https://www.udir.no/lk20/nor01-08/gyldighet-og-innfoering). For a spring 2026 assignment, use [NOR01-07](https://www.udir.no/lk20/nor01-07), valid through 31 July 2026. [NOR01-08](https://www.udir.no/lk20/nor01-08) took effect on 1 August 2026. Choose the appropriate section within that version, such as [Year 10](https://www.udir.no/lk20/nor01-08/kompetansemaal-og-vurdering/kv1110), [Vg3 general studies](https://www.udir.no/lk20/nor01-08/kompetansemaal-og-vurdering/kv1114) or [Vg3 supplementary studies (*påbygg*)](https://www.udir.no/lk20/nor01-08/kompetansemaal-og-vurdering/kv1115).

For Norwegian writing, follow the requested written standard, assignment and relevant writing sample. Use Bokmål when unspecified. Preserve Nynorsk where requested or indicated. Check spelling and inflection in the appropriate [Ordbøkene](https://ordbokene.no/) dictionary and link to the entry. Use the original text as evidence for interpretation. [NDLA's paragraph guide](https://ndla.no/nb/r/norsk-pb/slik-bygger-du-opp-et-avsnitt/8740f57143) can support writing practice.

| Task | A useful move |
| --- | --- |
| Textual analysis | Link a word or feature of form to an interpretation. Test another reading when the text supports it. |
| Discussion (*drøfting*) | Weigh the strongest objection against a claim and explain the limits of the conclusion. |
| Essay | Let a concrete example lead to a new question or reflection on the topic. |
| Short or extended response | Follow the brief's length, genre and use of attachments. Connect each main section to a stated criterion. |

When a teacher asks for more depth, choose a passage from the pupil’s draft and ask how a specific detail supports the reading. Possible practice tasks include modelling an evidence-based paragraph at Vg1, comparing a technique in two texts at Vg2 or testing an interpretation against an objection at Vg3. Adapt these examples to the pupil's actual criteria.
