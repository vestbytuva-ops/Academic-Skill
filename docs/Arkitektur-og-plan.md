# Architecture and development plan

<a id="én-ferdighet-med-flere-arbeidsmåter"></a>
## One skill, several workflows

[SKILL.md](../skills/academic-skill/SKILL.md) selects the response language, workflow and references. A task can require several workflows in sequence: a four-minute research talk may need source appraisal before slide planning. See the [workflow overview](../README.md).

| Stage | What happens |
| --- | --- |
| Task | Clarify the deliverable, assessment criteria and evidence. Choose tutoring, drafting or production. |
| Work | Read relevant files under `references/`. Use only writing samples and preferences supplied for this task. |
| Deliverable | Check the draft against its sources. For a requested file, inspect the result with available, authorized tools. |

Style observations can be approved, corrected, removed or disabled in conversation. The working profile applies to the current task. If a preference conflicts with genre requirements, show the conflict and let the user choose where the task allows.

<a id="kilder-og-pakking"></a>
## Sources and packaging

Academic guidance lives in [references](../skills/academic-skill/references). Teaching and exam practice share a reference. [Curriculum and assessment](../skills/academic-skill/references/curriculum.md) depend on school system, subject, level and year, independently of response language. The optional [expression checker](../skills/academic-skill/scripts/sjekk_uttrykk.py) compares text against user-approved source material at final review.

The [catalog](../tools/catalog.json) describes the single user-facing menu choice. The [root manifest](../plugin.json) supplies identity and metadata to client adapters. The [builder](../tools/build.py) generates metadata and three archives: standalone skill, ChatGPT plugin and Claude plugin. Archives are distributed outside the tracked Git source tree. See [build and release](Release.md).

<a id="videre-prøver"></a>
## Further validation

- Repeat the [workflow cases](../tests/workflows.json) before and after changes. Record which reference each task needs and evaluate the actual answer against the criteria.
- Test tasks where response language, location and curriculum differ. For file production, open DOCX, XLSX or PPTX in an independent reader and compare with the source material.
- Test corrections, removal and disabling of style preferences in conversation. Check that voice, numbers and quotations remain accurate.

[Source and attribution register](Kilderegister.md) · [Historical pilot results](Testresultater.md) · [Validation](Validation.md) · [Changelog](../CHANGELOG.md)
