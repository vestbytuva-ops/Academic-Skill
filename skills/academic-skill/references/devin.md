# Hand off a coding task to Devin

Use this workflow when the user asks for Devin. A request for a draft, a mention in project files or an available token gives no permission to start a cloud session. Respect course rules on outside help.

## Prepare a local brief

Choose one change, an authorized repository and revision, and checks that would expose a wrong result. Prefer a commit ID for reproducibility. Use synthetic examples and leave out names, student submissions, unpublished research, credentials, private links and logs. Review the text for sensitive data and conflicting instructions. The helper detects only a few credential patterns.

Try the [fictional example](../assets/devin.json) from the skill directory with the [Python helper](../scripts/devin.py). It requires only the standard library. The sample repository is blocked for submission.

```sh
python scripts/devin.py preview assets/devin.json --max-acu 2
```

The example asks for a test of changes between paired observations. Exactly one pair has both values, so the expected change is +3. A test that subtracts the two whole-column averages would miss the point.

For another task, write a fresh UTF-8 JSON file of at most 8 KiB with the same four fields. Use one line of text per field. Preview reads that file and the optional organization ID locally. It does not collect files, chat history or diffs. If the user wants a handoff only, deliver the text from `body.prompt` and stop. In a text-only client, draft the equivalent prompt directly. Include the request for a patch and test results without pushing, publishing or deploying.

## Start a session only with authorization

Use a Devin organization with access limited to the intended work. Scope instructions in a prompt cannot enforce repository permissions. Configure `DEVIN_ORG_ID` from **Settings → Devin API** and provide `DEVIN_API_KEY` through the host's secret manager as an environment variable. Keep the token out of chat, files and command arguments. A [v3 token](https://docs.devin.ai/api-reference/authentication) needs permission to use Devin sessions in that organization.

```sh
python scripts/devin.py preview brief.json --max-acu 2
```

Show the organization, the complete prompt and the requested session limit. The example uses two ACUs. Choose the user's budget. A [new cloud session](https://docs.devin.ai/api-reference/v3/sessions/post-organizations-sessions) can incur charges. The helper requests that Devin disable session memory. The organization can still retain the session.

Start one session only when the user explicitly authorizes sending this brief to that organization at that limit. Replace `CODE` below with the preview's `review_code`. The code detects changes to the request. It cannot establish user consent or prevent repeated submissions.

```sh
python scripts/devin.py create brief.json --max-acu 2 --confirm CODE
```

If creation times out or returns an unclear result, stop and check Devin for an existing session before considering a retry. Never start another session automatically.

## Check the result

For a requested [status check](https://docs.devin.ai/api-reference/v3/sessions/get-organizations-session), replace the example ID with the returned session ID.

```sh
python scripts/devin.py status devin-abc123
```

This sends one read request and shows limited session metadata. Report pending input or approval to the user. Review the patch in Devin, compare it with the brief and rerun the relevant tests locally where possible. Distinguish Devin's reported results from checks you performed. A finished session alone supplies no evidence that the patch works.
