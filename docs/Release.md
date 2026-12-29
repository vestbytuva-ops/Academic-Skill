# Release packages

The repository ships one installable directory at [skills/academic-skill](../skills/academic-skill). The [root manifest](../plugin.json) supplies the identity used by the Codex and Claude marketplaces. The skill includes references, evaluation prompts, the optional Norwegian text checker and the visual scripts and examples.

Use the [release page](https://github.com/vestbytuva-ops/Academic-Skill/releases/latest) to check which files are actually attached. As checked on 29 December 2026, [v5.0.0](https://github.com/vestbytuva-ops/Academic-Skill/releases/tag/v5.0.0) has only source archives. To use the new research and slide workflows, build both uploads from the revision containing the changes. Its version marker is still 5.0.0.

## Build the uploads

For an approved new release, set the numeric `major.minor.patch` version in [plugin.json](../plugin.json). The builder generates the client manifests and [standalone version file](../skills/academic-skill/VERSION). Commit those files together. The [update checker](../skills/academic-skill/references/updates.md) compares the installed number with GitHub’s latest published stable release. A branch push, a draft release or a prerelease will not announce an update. For a stable release, use the matching `vMAJOR.MINOR.PATCH` tag and attach both tested ZIPs. Never label a development build as a published release on the strength of its version file alone.

Build and test from the root of the reviewed checkout. Regular development builds keep the existing version.

```sh
python tools/build.py
python -m unittest discover -s tests
python tools/build.py --check
```

The package tests use the dependencies in `requirements-dev.txt`. Put Pandoc with citeproc on the command line for the Markdown, conversion, preview and bibliography export checks. Both archives are generated under the ignored `dist/` directory.

For a build containing the [four citation styles](../skills/academic-skill/assets/csl/ATTRIBUTION.md), keep the original CSL files and their attribution together under `assets/csl/` in both uploads. These files come from [Citation Style Language](https://citationstyles.org/) under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). The Pandoc executable used by the tests stays outside the packages.

| Filename | Upload screen | First relevant paths in the ZIP |
| --- | --- | --- |
| `dist/academic-skill.zip` | Claude **Upload a skill** or a compatible single-skill importer | `academic-skill/SKILL.md`, then the skill's `agents/`, `references/`, `scripts/` and `evals/` files |
| `dist/academic-skill-claude-plugin.zip` | Claude **Upload a plugin** | `.claude-plugin/plugin.json` at the archive root and the skill under `skills/academic-skill/` |

GitHub's **Code → Download ZIP** downloads the entire repository in a file such as `Academic-Skill-main.zip`. If an upload rejects this file, extract the source and build the ZIP listed for your upload screen.

Both release ZIPs contain the academic, visual and game development workflows. For Codex, install the skill or the source marketplace. For ChatGPT Work, use GitHub import in an eligible workspace. Public directory approval and workspace enablement are handled by the host. [Platform instructions](Compatibility.md) · [Claude's upload requirements](https://platform.claude.com/docs/en/manage-claude/plugins-api#upload-requirements)

## Share the files separately from the source

After `--check` succeeds, move the two ZIPs from `dist/` to a sibling directory such as `../Academic-Skill-ferdig/`. This leaves the checkout free of built archives. Running the builder again recreates both ZIPs locally. A GitHub Release can attach the two reviewed files as assets.

Git ignores `dist/` when adding files to the repository. Windows **Compress to ZIP** includes files that remain in the directory you select, even when Git ignores them. For a Git source snapshot, write the archive outside the checkout, for example with `git archive --format=zip --output=../Academic-Skill-source.zip HEAD`. This exports committed files and omits the local build products.

## Review a release

1. Select Academic Skill in the target client and supply “Page 3 says six of ten preferred A. I claim everyone preferred A.” Check that the response identifies the contradiction and the passage it used.
2. Ask for oral practice from a short note and request one question at a time. Check that the student can answer before seeing the solution.
3. Ask for a four-minute presentation based on “9 of 14 felt more confident, no comparison group”. Check that the timings add up and the interpretation stays within the evidence.
4. In a new chat without an explicit selection, try the unrelated C programming and sales-copy cases. Record the actual result and host. [Workflow cases](../tests/workflows.json) · [Validation record](Validation.md)

The project has no declared repository software license. The owner should resolve the licensing choice before a submission that requires one. [Source and attribution register](Kilderegister.md)
