# Release packages

The repository ships one installable directory at [skills/academic-skill](../skills/academic-skill). The [root manifest](../plugin.json) supplies the identity used by the Codex and Claude marketplaces. The skill includes references, evaluation prompts, the optional Norwegian text checker and the visual scripts and examples.

Choose the ZIP for your client from the [v6.3.0 release](https://github.com/vestbytuva-ops/Academic-Skill/releases/tag/v6.3.0). The table below shows the local build paths. Release assets use the same filenames.

## Build the uploads

For an approved new release, set the numeric `major.minor.patch` version in [plugin.json](../plugin.json). The builder generates the client manifests and [standalone version file](../skills/academic-skill/VERSION). Commit those files together. The [update checker](../skills/academic-skill/references/updates.md) compares the installed number with GitHub’s latest published stable release. A branch push, a draft release or a prerelease will not announce an update. For a stable release, use the matching `vMAJOR.MINOR.PATCH` tag and attach all three tested ZIPs. Never label a development build as a published release on the strength of its version file alone.

Build and test from the root of the reviewed checkout. Regular development builds keep the existing version.

```sh
python tools/build.py
python -m unittest discover -s tests
python tools/build.py --check
```

The package tests use the dependencies in `requirements-dev.txt`. Put Pandoc with citeproc on the command line for the Markdown, conversion, preview and bibliography export checks. All three archives are generated under the ignored `dist/` directory.

Before distributing a new build, check the [bundled-material inventory](../skills/academic-skill/references/third-party-notices.md) against the actual source tree and all three archive layouts. Preserve the CSL attribution and the game-development license and notice beside their resources. Verify provenance of original scripts, graphics, templates and examples; a link to background reading is not a license for copied material. The project itself has no declared license: the maintainer must decide its license or distribution policy and any asset exceptions. Do not silently assign that decision or treat third-party terms as a blanket license. A new license is not implied by this checklist.

For a build containing the [four citation styles](../skills/academic-skill/assets/csl/ATTRIBUTION.md), keep the original CSL files and their attribution together under `assets/csl/` in all three uploads. These files come from [Citation Style Language](https://citationstyles.org/) under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). The Pandoc executable used by the tests stays outside the packages.

| Filename | Upload screen | First relevant paths in the ZIP |
| --- | --- | --- |
| `dist/academic-skill.zip` | Claude **Upload a skill** or a compatible single-skill importer | `academic-skill/SKILL.md`, then the skill's `agents/`, `references/`, `scripts/` and `evals/` files |
| `dist/academic-skill-chatgpt-plugin.zip` | ChatGPT **New plugin** | One [portable manifest](https://developers.openai.com/plugins/build/plugins) at `plugin.json`, its icon at `assets/icon.png` and the skill under `skills/academic-skill/` |
| `dist/academic-skill-claude-plugin.zip` | Claude **Upload a plugin** | `.claude-plugin/plugin.json` at the archive root and the skill under `skills/academic-skill/` |

GitHub's **Code → Download ZIP** downloads the entire repository in a file such as `Academic-Skill-main.zip`. If an upload rejects this file, extract the source and build the ZIP listed for your upload screen.

All three release ZIPs contain the academic, visual and game development workflows. For Codex, install the skill or the source marketplace. For ChatGPT Work, use GitHub import in an eligible workspace. Public directory approval and workspace enablement are handled by the host. [Platform instructions](Compatibility.md) · [Claude's upload requirements](https://platform.claude.com/docs/en/manage-claude/plugins-api#upload-requirements)

## Verify a tagged build

The [manual workflow](../.github/workflows/verified-assets.yml) separates release preparation from publication. Ordinary pushes and pull requests run validation only. The workflow has no operation to create a tag, create a release, publish a draft, update a published asset or delete a conflicting upload. It is intended for a future approved release. Its network calls have been simulated, with no live draft upload in this change.

1. Obtain approval for the exact version and commit. Complete the attribution and license review. Ensure the reviewed revision contains the matching numeric root manifest, generated files, skill `VERSION` and this workflow. Review the dependency changes before allowing execution.
2. On a clean checkout of the existing tag, run the identity check **before** rebuilding. Set `TAG` and `COMMIT` below to the approved stable tag and full commit ID, then use a new staging directory outside the checkout.
3. Compare the three uploads in the target clients. Keep the checksum file with those exact bytes. Source-code archives from GitHub have a different layout.

```sh
python -B -S tools/release_check.py "$TAG" --commit "$COMMIT"
python tools/build.py
python -m unittest discover -s tests
python tools/build.py --check
python -B -S tools/release_check.py "$TAG" --commit "$COMMIT" --stage ../verified
```

The [release checker](../tools/release_check.py) peels annotated tags, checks tracked and untracked changes, compares generated client files in memory, checks all three ZIPs against the build, extracts each to a temporary directory and compares installed bytes. `SHA256SUMS` is sorted by archive name and lists only the three ZIPs. Keep `dist/` limited to the three ZIPs.

## Attach files to an approved draft

A maintainer must already have an existing stable tag at the selected `main` commit and a matching, unpublished, non-prerelease draft with a known numeric release ID. In Actions select **Verify uploads for an approved draft**, choose `main` and supply the tag, numeric draft ID and literal `ATTACH <tag> <id>` with the placeholders replaced. The workflow is deliberately unavailable for older unrelated tips and refuses a moving tag. If `main` has advanced, review the exact tag separately and use the local checks above. Never relabel a newer development build.

The read-only job checks the revision and runs the test suite. It passes four files and an independent checksum digest to a separate job. Only that job has repository write permission. Its [delivery client](../tools/github_delivery.py) checks the remote tag and draft state before each addition, skips byte-identical assets and checks all four files again by authenticated download. Do not edit the tag or publish the draft during this process. GitHub has no atomic multi-file attachment operation.

**Recovery.** After a timeout, inspect the release and its assets before trying again. A rerun can add missing files. A differing file, duplicate name or incomplete upload stops the process. Keep the evidence, check the exact approved commit and contact the maintainer to resolve any conflict. No automatic replacement is attempted. A published release uses a read-only check. Publication requires a separate decision.

After publication, place the three actual downloads and `SHA256SUMS` in an otherwise empty directory and run `python -B -S tools/release_check.py "$TAG" --commit "$COMMIT" --verify-downloads ../downloaded` on the matching built checkout. To check both the public URLs and bytes directly, set `RELEASE_ID` to the numeric ID and `DIGEST` to the SHA-256 of the **locally verified** checksum file. This command sends no GitHub credentials.

```sh
python -B -S tools/github_delivery.py ../verified --mode published --repository vestbytuva-ops/Academic-Skill --tag "$TAG" --commit "$COMMIT" --release-id "$RELEASE_ID" --sums-digest "$DIGEST"
```

GitHub references, checked 31 December 2026, cover [manual dispatch](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_dispatch), [pinning actions](https://docs.github.com/en/actions/reference/security/secure-use), [artifact verification](https://docs.github.com/en/actions/tutorials/store-and-share-data), [draft visibility](https://docs.github.com/en/rest/releases/releases) and [asset uploads and downloads](https://docs.github.com/en/rest/releases/assets).

## Share the files separately from the source

After `--check` succeeds, move the three ZIPs from `dist/` to a sibling directory such as `../Academic-Skill-ferdig/`. This leaves the checkout free of built archives. Running the builder again recreates all three ZIPs locally. A GitHub Release can attach the three reviewed files as assets.

Git ignores `dist/` when adding files to the repository. Windows **Compress to ZIP** includes files that remain in the directory you select, even when Git ignores them. For a Git source snapshot, write the archive outside the checkout, for example with `git archive --format=zip --output=../Academic-Skill-source.zip HEAD`. This exports committed files and omits the local build products.

## Review a release

1. Select Academic Skill in the target client and supply “Page 3 says six of ten preferred A. I claim everyone preferred A.” Check that the response identifies the contradiction and the passage it used.
2. Ask for oral practice from a short note and request one question at a time. Check that the student can answer before seeing the solution.
3. Ask for a four-minute presentation based on “9 of 14 felt more confident, no comparison group”. Check that the timings add up and the interpretation stays within the evidence.
4. In a new chat without an explicit selection, try the unrelated C programming and sales-copy cases. Record the actual result and host. [Workflow cases](../tests/workflows.json) · [Validation record](Validation.md)

The project has no declared repository software license. The owner should resolve the licensing choice before a submission that requires one. [Source and attribution register](Kilderegister.md)
