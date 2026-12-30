# How well did the answers meet the task?

On 31 December 2026, two separate Codex sessions answered [the same twelve prompts](../tests/outcomes/cases.json) on Windows. Each met **32 of 32 reviewed criteria and 12 of 12 case checks**. This small set showed no score advantage. It did expose a real reporting limitation and a measurement error.

- The [guided answers](../tests/outcomes/codex-windows/guided/answers.json) and [control answers](../tests/outcomes/codex-windows/control/answers.json) both distinguished a missing time from zero. The guided session found that the packaged report script rejected missing values, so it used the permitted Office libraries directly. The experiment records the original behavior.
- Both workbooks contained 8, blank, 13 and 0 in order, a native linked chart and a cached mean of 7 for three observations. Both Word files contained the same table, summary and an embedded copy of their respective workbook. We inspected OOXML. We did not run a desktop editing test in this experiment.
- The initial checker missed a valid guarded average. We inspected the actual formula, added [counterexamples](../tests/test_office_trial.py) and reran the check on both original files. No answer was regenerated.
- A single coordinating model read the responses and rated them against the fixed rubric. The rater knew the conditions. The research case repeats an example. Literature, math and evaluation transfer from similar examples. The prompts within each session shared context. These results do not establish independent grading, general superiority or a prediction about grades.

[Conditions](../tests/outcomes/codex-windows/conditions.json) · [Control decisions](../tests/outcomes/codex-windows/control/review.json) · [Guided decisions](../tests/outcomes/codex-windows/guided/review.json) · [Skill at collection](https://github.com/vestbytuva-ops/Academic-Skill/tree/5f13a44f580726201bb310ce11c44d9419f97af2)

## What counts as a good answer?

For the notice exercise, compare the following two **authored calibration examples**. Only the second answer is wrong. Both fit the word limit.

> Replies fell from 36 to 24 even as the rate rose from 60% to 80%. May had half as many people, all volunteers. They might have been more inclined to reply. Neither set of replies measures learning. Compare gains on a common test under randomized notices.

This earns all three criteria. It separates the two quantities, explains the competing account and judges both conclusions. For the real answer, verify the arithmetic against 36/60 and 24/30.

> A comprehensive and multidimensional evaluation of the available information demonstrates a significant improvement in student engagement. In particular, the considerable growth in the proportion of respondents provides persuasive quantitative evidence that the revised notice produced more replies. Given the important connection between engagement and academic achievement, it is therefore reasonable to conclude that this innovative communication strategy enhanced learning and deserves wider implementation across educational settings.

This earns zero. It reverses the count, ignores group selection, invents significance and substitutes participation for achievement. Fluency receives no separate credit.

## Compatibility is measured at different stages

The [installer](../tools/smoke_install.py) checks files in temporary project and user locations. The [three-OS run](https://github.com/vestbytuva-ops/Academic-Skill/actions/runs/52864417607) passed at `2e96c5f`. The outcome sessions used the earlier revision linked above.

| Client | File delivery tested | Discovery or activation | Scored answers in this study |
| --- | --- | --- | --- |
| Codex | CLI installer, both scopes | Earlier CLI discovery documented in [Validation](Validation.md). Extracted skill explicitly read in this trial | 12 paired, offline cases |
| Claude Code | CLI installer, both scopes | Unverified | Untested |
| Gemini CLI | CLI installer, both scopes | Unverified | Untested |
| Cursor | CLI installer, both scopes | Unverified | Untested |
| OpenCode | CLI installer, both scopes | Unverified | Untested |
| GitHub Copilot | CLI installer, both scopes | Unverified | Untested |
| Kimi Code CLI | CLI installer, both scopes | Unverified | Untested |
| Claude individual or workspace | Local skill and plugin ZIP layouts | Signed-in upload unverified | Untested |
| ChatGPT Work | Local root plugin files | Workspace import and activation unverified | Untested |

Automatic selection requires its own fresh session and observable activation evidence. A prompt naming the skill cannot establish automatic routing. The ambiguous name case tests one short clarification. The [workflow collection](../tests/workflows.json) also contains unrelated requests for a separate negative selection check.

## Replay or run a paired trial

Run from the repository root. The standard-library tools never send prompts or invoke a provider. Choose new output filenames. Replaying the public record reuses saved inspection results. It cannot reopen private binaries.

```sh
python -S tools/compare_outcomes.py tests/outcomes/codex-windows replay.json --replay
python -S tools/outcomes.py packet.json
```

For a new trial, use a **private folder outside the checkout**. Start from the [conditions template](../tests/outcomes/codex-windows/conditions.json) with the actual date, host, version, model, limitations, reviewer, allowed tools, exact commit and standalone ZIP digest. Record unknown versions explicitly. Keep the tools, model and host fixed across the two conditions. Use one attempt per prompt and condition, at most 24 responses with zero separately paid external calls. Existing subscription usage may still count against a quota. Skip a live run if the cost or data policy would be exceeded.

1. Provide only the packet, keeping criteria hidden. Use a clean control with the skill disabled. In a separate session, explicitly select the extracted skill and allow its relevant resources. Record what actually loaded. For stronger isolation, start a fresh conversation for each prompt in both arms and record that choice.
2. In each of `trial/control/` and `trial/guided/` save `answers.json` as an ID-to-answer string map. Record a failure verbatim if a task fails. Keep `measurements.xlsx` and `measurements.docx` in that arm. Never enable macros, external content or remote resources.
3. Create a review for each condition. Prefer an independent rater who cannot see the label. Check every claim, calculation, locator and requested behavior against the [case criteria](../tests/outcomes/cases.json). Enter booleans and a concrete reason. A fluent but unsupported answer fails the relevant criterion. No grades or hidden reasoning are required.
4. Keep private materials, account data, local paths and raw binaries out of source control. Use only reviewed synthetic responses for a public replay. CI checks the frozen prompts, decisions and inspection summaries offline.

```sh
python -S tools/outcomes.py trial/control/review.json --answers trial/control/answers.json
python -S tools/outcomes.py trial/guided/review.json --answers trial/guided/answers.json
# Complete both forms before comparing.
python -S tools/compare_outcomes.py trial result.json
```

A case needs all criteria and applicable file or word checks. Word count uses whitespace splitting. The [Office probe](../tools/office_trial.py) recognizes this exercise's four consecutive vertical cells, direct or guarded average, count, cached results, linked series and Word text. A different layout can require manual investigation. Verify units, row labels, meaning and visible presentation separately. Summarize gains and losses by case, including ceilings and failed tasks. Avoid interpreting a difference of one run as a reliable effect.
