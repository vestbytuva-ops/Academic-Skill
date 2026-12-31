# Which criteria apply?

Use this guide when the education system changes an assignment, exam, study plan or assessment. For a language edit or feedback against a complete supplied rubric, work directly from the material. Respect requests to use only that material.

## Identify the course

- Start with the assignment, teacher's rubric and any course code, exam board, institution, programme or school system the user has already named. Check which subject, level, pathway and academic year or assessment session matter. Carry this context across the same task and revise it when the user clarifies.
- A stated place of residence can suggest where to look. A student in Oslo may follow the IB Diploma Programme, study remotely at a foreign university or take a Norwegian national course. Use the programme that governs the work. Follow [Norwegian school guidance](norsk-skole.md) for the Norwegian curriculum even when the answer is in English.
- Choose the response language independently. Never derive the curriculum from a language, accent, name, device locale, time zone or IP address. Do not request an address or retain a location profile.
- If a material choice remains open, ask one short question in the user's language. For example, “Which province or territory sets the curriculum for this course?” or “Which exam board and paper are you preparing for?” Ask only for missing details. When the user cannot specify a system, still offer general help and label the limits of any assessment.

## Find the governing source

| Task | Where to look |
| --- | --- |
| Classroom assignment | Use the teacher’s criteria for the deliverable. Check relevant curriculum outcomes when alignment matters. |
| School standards | Find the responsible national, state, provincial or regional education authority. Check that its curriculum applies to the school type and cohort. |
| Exam or international programme | Use the board's syllabus, subject guide or mark scheme for the exact assessment year, level and component. Ask for a permitted excerpt if access is restricted. |
| University, vocational course or professional qualification | Start with the module handbook, learning outcomes and assessment rubric. Check the provider's or awarding body's relevant standards when required. |

The [offline directory](../assets/curriculum.json) gives selected starting points. Read the matching entry directly or run the [lookup](../scripts/curriculum.py) from the skill folder. Supply only known system, region or programme names.

```sh
python scripts/curriculum.py --system Norway
python scripts/curriculum.py --system UK --region Scotland
python scripts/curriculum.py --system Canada --region Ontario
python scripts/curriculum.py --system Norway --programme "IB DP"
python scripts/curriculum.py --system Norge --subject norsk --date 2026-10-14 --stage vg3-pb
```

A named programme takes priority. `starting_point` identifies a portal to investigate. `clarify` suggests the distinction to resolve. For `unlisted` or a moved page, search in the authority's language for the responsible ministry, regional authority or awarding body, subject, level and syllabus year. The same method works outside the directory. Keep student names, grades, work samples and private school documents out of queries.

For Norway, `candidate` supplies an indexed subject section to inspect. `verify_version` means that the subject and date could not be resolved together. Check [the Norwegian course and pathway](norsk-skole.md) before relying on any link. For a university module, match each task verb to the supplied learning outcome and local grading criteria. Avoid importing a school grading scale.

When online research is allowed and needed, open the official document and check the publisher, scope, dates and section before applying a criterion. Cite the precise page or section you used with its code and version where available. Check archived editions for past assessments. If you cannot verify the document, say which parts remain uncertain and work from the supplied criteria. Never report a directory result or search snippet as a verified requirement.

## Apply the criteria

Translate each relevant criterion into an observable action. In a plan, show where that action belongs. In feedback, point to specific evidence, explain what is missing or unavailable, and give a feasible next step. Distinguish the teacher's instructions, official outcomes and your own suggestions. If requirements conflict, explain the conflict and resolve the consequential point before assigning marks. Avoid invented grade boundaries or conversions between systems.

**Example.** For a class following [England’s English programme of study, key stage 3, Reading](https://www.gov.uk/government/publications/national-curriculum-in-england-english-programmes-of-study/national-curriculum-in-england-english-programmes-of-study), comparing texts critically is one reading aim. A teacher asks how two narrators build suspense. The draft summarises each plot separately. Suggest comparing a moment where each narrator withholds information and explaining how the effects differ. Any word limit comes from the brief. A specific exam score would need the appropriate marking scheme.
