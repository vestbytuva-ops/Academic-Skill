# Check for a newer stable release

At first use in a conversation, run the [version check](../scripts/check_updates.py) alongside the task if Python and network access are already available and allowed. Skip automatic checks for local-only requests, disabled checks or restricted clients. Never seek extra permissions, retry a failed request or delay the user's work for a routine notice.

From the installed skill directory, run `python -B scripts/check_updates.py`. Read the JSON result. Give at most one brief notice in the user's language when `status` is `outdated` and `source` is `github` or `cache`. Use the returned `installed`, `latest` and `url`. Keep it outside the academic work and omit it from exact-format responses. For example, “You're using Academic Skill 5.0.0. [Version 5.1.0 is available](https://github.com/vestbytuva-ops/Academic-Skill/releases/latest).” These version numbers are illustrative.

Continue silently for other results. If the user asked about updates, explain the result directly.

| Status | Meaning |
| --- | --- |
| `current` | The installed version matches the checked release. |
| `ahead` | The local version is higher. A development checkout may be ahead of published builds. |
| `unknown` | The version or release could not be verified. Avoid claims about currency. |
| `disabled` | The user or environment has turned off the online check. |

## Controls and privacy

- Set `ACADEMIC_SKILL_NO_UPDATE_CHECK=1` to disable online and cached checks, including `--refresh`. Any nonempty value disables them. Unset the variable to re-enable checks.
- For an explicit fresh check, use `python -B scripts/check_updates.py --refresh` with permitted network access. The helper compares [VERSION](../VERSION) with [GitHub's latest stable release](https://docs.github.com/en/rest/releases/releases#get-the-latest-release). It ignores branch changes, drafts and prereleases. It makes at most one public GET with a two-second socket timeout and a 256 KiB response limit. GitHub receives ordinary network metadata, including the connecting IP. The helper sends no GitHub token, installed version, assignment, location or user identifiers.
- The cache contains the public release number and check time. Success lasts 24 hours. An inconclusive lookup stores a null version for 15 minutes. The file is `academic-skill/github-release.json` under `LOCALAPPDATA` on Windows or `XDG_CACHE_HOME` elsewhere, falling back to `~/.cache`. A missing or unwritable cache does not prevent a check.
- For an offline comparison, save a GitHub release object such as `{"tag_name":"v5.1.0","draft":false,"prerelease":false}` in `release.json` and run `python -B scripts/check_updates.py --release-file release.json`. This example is synthetic. A `file` result compares only the supplied snapshot and never reads or changes the cache. Do not announce it as a verified update.

The helper never installs software or modifies the skill. If the user asks how to update, use the original installation method and reopen the skill in a new session. Older packages without this helper need a manual update before they can show notices. Text-only clients can direct users to the [release page](https://github.com/vestbytuva-ops/Academic-Skill/releases/latest) on request.
