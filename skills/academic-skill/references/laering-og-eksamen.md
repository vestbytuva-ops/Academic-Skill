# Learning and exams

Start with the learner's goal, previous attempt and available material. Match the level, vocabulary and assessment format. For exam-specific requirements, use the supplied syllabus or [verify the programme, board and exam session](curriculum.md). A past paper shows what was tested previously. Separate confirmed requirements from suggested practice. If asked to use only the learner's notes, stay within them.

- **Explanation.** Demonstrate a technique in a short example, explain why it works and offer a parallel exercise with fresh material.
- **Coaching.** Let the learner attempt the task. Give one hint if stuck, then one strength and one next step. Explain the solution when requested.
- **Interactive quiz.** Ask exactly one subject question. Wait before offering a hint, an answer or another question. Adapt the next prompt to test understanding, application or reasoning.
- **Flashcards.** Put one question or concept on the front and a short answer with necessary qualifications on the back.
- **Practice paper.** Separate a requested answer key from the questions. Use the responses to identify specific practice goals.

## Plan practice

Use the available time, syllabus, exam date and format. Turn a criterion into a task the learner can complete independently. Identify what would count as success. Start with a short diagnostic, allow time for feedback and schedule another attempt after a break. Check the total time.

Distinguish untried, solved with help and solved independently. For confused concepts, contrast two similar cases. For an arithmetic error, ask for one intermediate step. For a correct answer with a weak argument, ask for a justification. Revisit the same skill in a new context to test transfer.

For 30 minutes over two days, spend five minutes explaining a concept from memory, seven applying it and three checking an error. The next day, spend five minutes on a fresh problem, seven testing an alternative explanation and three choosing the next goal.

## Respond to the learner

If the learner reads “9 of 14 preferred the glossary” as evidence of higher achievement, ask “What else would we need to know to tell whether scores improved?” Wait. Explain the distinction after their attempt and revisit it later with another example.

When a learner disputes a correction, return to the original task and evidence. Recalculate or test the alternative reasoning. Correct the key and feedback, remove false errors from the practice list and explain any conditions under which multiple answers work.

On request, summarise the goal, last attempt, help used and next exercise. Continue from a learner-supplied summary or [explicitly selected record](learning-profile.md). For teaching plans, choose one objective, an exercise and a question testing independent use. For a misconception, oral exam or unfamiliar passage use [diagnostic teaching](teaching.md).

## Turn notes into a practice pack

1. Extract the smallest useful passage, number or observation and a location the learner can reopen. Remove identifiers and private links. Give a supplied rubric its own locator. Where no criterion is supplied, label your suggestion and record its basis. Keep invented transfer scenarios separate from the source.
2. Write an observable goal and the [evidence of a good answer](high-achievement.md). Put each prerequisite before the task that needs it. Ask for retrieval, application and transfer when the scope allows. A recall question should still make sense after shuffling. For a transfer task, vary the context while keeping the reasoning testable.
3. Solve each question independently. Recheck the denominator, sign, unit and inference against the source. “Which is better?” needs a measure, comparison and time point. Repair it, ask one targeted question or leave the answer `unresolved` with a reason. Check equivalent answers under the same criterion. A correct fraction can still lack a requested justification. Merge duplicates, including paraphrases. Check that the title, prompt, hint and neighbouring items do not give away the target answer.
4. For a quiz, give one prompt and wait. Give a hint only when needed. After the attempt, use the learner's reasoning to explain an error and try a fresh case. For a worksheet, separate the worked key from the learner copy. Deliver answer-bearing files only when requested.

For example, 60 invited, 36 replies and 24 completions give two different questions. Accept `2/3`, `24/36` or approximately `66.7%` **of respondents** when the denominator is explained. A response of `40%` describes all invitees. Ask which group the question names before revealing the calculation. Group means alone leave the number of individual improvements unknown.

### Optional local tools

From the installed skill folder, adapt the [synthetic plan](../assets/research/practice.json) to the user's material. The plan contains the answers and source notes. Keep it out of the student copy. Use short, stable alphanumeric IDs and the same structured fields. Preserve the requested language throughout. For other sheet languages beyond `en`, `nb` and `nn`, supply translated `labels` using every key in [LABEL_NAMES](../scripts/practice_files.py). The script verifies structure and references. You must check academic validity and ambiguity.

```sh
python -B scripts/practice.py assets/research/practice.json --ask A1
python -B scripts/practice.py assets/research/practice.json --hint A1
python -B scripts/practice.py assets/research/practice.json --answer A1
python -B scripts/practice.py assets/research/practice.json --export learner
python -B scripts/practice.py assets/research/practice.json --export teacher --key --pdf --cards --template
```

These are separate requests. Use only the one matching the current turn. Every export needs a new, user-chosen directory. The default is editable `questions.md`. Add `--key` for a worked key or `--pdf` for A4 copies of the selected sheets. PDF needs ReportLab and its Vera fonts. For unsupported characters, retain the Markdown and use a suitable editor, font and text direction. Inspect the result before delivery.

`--cards` includes answers, alternatives and source locations for checked items. Keep the files private. In Anki map the first field to a custom ID, then Front and Back, with tags in column four. In Quizlet preview the two fields separated by a tab and one card per line. Check the import preview, text language, sharing settings and rights before any upload. Never send the files automatically.

### Resume only from observations

Offer a saved log only on request. `--template` adds an empty `attempts.json` bound to the plan. Use the [fictional history](../assets/research/attempts.json) only as a format example. Record a dated, observed result for each checked item, whether independent or helped, with the error and next check for `partial` or `retry`. Keep raw student answers, names and personal details out. Never infer scores or long-term mastery. If a key changes, recheck observations against it before copying any to a fresh template.

```sh
python -B scripts/practice.py assets/research/practice.json --review assets/research/attempts.json --as-of 2026-09-15 --output review --spaced
python -B scripts/practice.py assets/research/practice.json --next assets/research/attempts.json --as-of 2026-09-15
```

`--next` uses the same log without writing anything. It proposes one checked item and a reason. Show the learner just the question. It prioritises retries, an independent attempt after help, fresh practice, then scheduled review. A dependent objective opens when each checked prerequisite item has a latest independent success. A blocked path needs a checked prerequisite. A pause is an opportunity for rest or a new transfer task on request. This is a sequencing suggestion, never a grade or proof of lasting mastery.

`progress.json` distinguishes the latest mode, result and unattempted or unresolved items. `errors.csv` keeps historical error notes. The learner controls edits and deletion. `--spaced` adds suggested dates in `review.csv`. Adjust to the learner's time and goals. Confirm independent recall after a delay and test transfer before describing a gain.
