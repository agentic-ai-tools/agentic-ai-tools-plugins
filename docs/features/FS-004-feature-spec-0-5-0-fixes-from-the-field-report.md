---
type: Capability
title: "feature-spec 0.5.0: fixes from the field report"
description: "Makes the feature-spec tool announce every push, branch, and file it touches, keep specs off the default branch, record repository settings, print portable commands, prove that each acceptance criterion has a test before shipping, and amend shipped specs with one command."
tags: [feature-spec]
x-fs-id: FS-004
x-fs-status: implemented
x-fs-repo: agentic-ai-tools-plugins
x-fs-requirement: "ADR-029"
x-fs-parent: ""
x-fs-depends-on: [FS-001]
x-fs-deprecates: [FS-001.3.1, FS-001.6.1, FS-004.3.4, FS-004.3.5, FS-004.3.10, FS-004.6.4, FS-004.6.5, FS-004.6.10, FS-004.3.17, FS-004.6.17]
x-fs-created: "2026-12-11"
---

# FS-004 feature-spec 0.5.0: fixes from the field report

Original prompt: [FS-004 prompt](prompts/FS-004.md).

## 1. Context

A session used `feature-spec` 0.3.0 to write, plan, build, and ship one spec in another repository, and reported these problems:

- **Hidden side effects.** `new` wrote the spec, the prompt log, the indexes, and a `.gitattributes` line straight onto `main`. It pushed a reservation ref to `origin` and printed only the spec path. It changed `.gitattributes` and created `docs/index.md` without saying so. The user's rule is that nobody changes `main` directly, and the files had to be moved to a branch by hand. `plan` warns about this, but only after the work has started on the wrong branch.
- **Docs lint broke.** The YAML front matter in `docs/index.md` failed the repository's markdown linter, whose config did not allow front matter. The spec template also triggers MD025 because of the front-matter title plus the `# FS-NNN` heading.
- **The edit hook blocks the documented order of steps.** The skill says to set `description` and then run `reindex`. The hook fires between the two and refuses the edit with "index description differs from frontmatter".
- **`claim` prints nothing on success.** Without that line, nobody knows whether a claim was recorded.
- **Repository facts have nowhere to go.** The answer "there is no design repository" is asked again for every spec. Specs from an earlier tool under `specs/` are invisible to `index` and to the reviewer.
- **Prompts break across machines and versions.** Plan prompts carry the absolute path of the plugin cache, version folder included (FS-001.3.1). The path breaks after a plugin update, on another machine, and in a plan committed to the repository.
- **Nothing proves coverage.** The plan prompt says every criterion maps to a test, but nothing shows it, and `ship` does not check.
- **Section 4 drifts from the claim.** Test files found during planning were claimed but not listed in section 4.
- **Ship timing and amending were unclear.** After `ship`, a defect report changed two requirements of an `implemented` spec, and the changelog line was written by hand.
- **Prompt input is file only.** `new` needs a temporary file, which is awkward where long heredocs fail.

The reviewer agent's typed findings worked well and stay as they are.

The plugin's design is ADR-029. This spec changes only the `feature-spec` plugin, and builds on FS-001, which adds `add`, `approve`, and the claim and ship changes.

## 2. Scope

### In scope

- `spec_tool.py`: changes to `new`, `check`, `claim`, `design`, `index`, `plan`, and `ship`. New `coverage` and `amend` commands. An optional settings file, `docs/features/spec-tool.json`.
- The edit hook, the `write-spec` and `plan-spec` skills, and the `spec-reviewer` agent.
- Tests, the plugin version (0.5.0), and the changelog.

### Out of scope

- Running a repository's markdown linter from `check` or a hook. `new` warns instead.
- Removing front matter from the documents `new` writes. OKF requires it.
- Changing the `spec-reviewer` report format.
- Comparing a branch's diff with section 4 in `check --base`. `claim` warns instead.

## 3. Requirements

- **FS-004.3.1** When the current branch is the default branch, which is `origin/HEAD`'s target or else `main`, `spec_tool.py new` creates and switches to `feat/<first reserved ID in lower case>-<slug of the first title>` after reserving and before writing any file, and prints `switched to new branch <name>`. When that branch already exists, it writes no file, and exits non-zero with a message that names the branch and the reserved IDs.
- **FS-004.3.2** `spec_tool.py new` prints `reserved <ID> at refs/feature-specs/<ID> on origin` for each ID it reserves.
- **FS-004.3.3** `spec_tool.py new` prints every file it created or changed, one path per line. The `.gitattributes` line adds that the union merge keeps both branches' index lines, and the `docs/index.md` line adds that it lists the repository's OKF documents. It prints no file whose content did not change.
- **FS-004.3.4** When the repository root holds a markdownlint config (`.markdownlint*` or `.markdownlint-cli2.*`), a pymarkdown config (`.pymarkdown*`), or a `[tool.pymarkdown]` table in `pyproject.toml`, `spec_tool.py new` prints a warning that names the file and says that the documents it writes start with YAML front matter. For a pymarkdown config it advises enabling `extensions.front-matter.enabled`. For a markdownlint config it advises setting MD025's `front_matter_title` to `""`.
  > Deprecated by [FS-004.3.15](FS-004-feature-spec-0-5-0-fixes-from-the-field-report.md) on 2026-12-12.
- **FS-004.3.5** `spec_tool.py check --reindex` runs `reindex` before it checks. The edit hook runs `check --reindex` on the edited file, so a changed `description` does not block the edit.
  > Deprecated by [FS-004.3.16](FS-004-feature-spec-0-5-0-fixes-from-the-field-report.md) on 2026-12-12.
- **FS-004.3.6** `spec_tool.py claim` prints `claimed <ID> on <branch> at refs/feature-specs/claims/<ID>: <files>` once the claim ref is pushed and, where FS-002.3.6 applies, the plan is copied.
- **FS-004.3.7** When `docs/features/spec-tool.json` sets `"design": "none"`, `spec_tool.py design` prints `design: none (recorded in docs/features/spec-tool.json)`. When it sets `"design"` to a path relative to the repository root, `design` uses that folder as the design repository. When the file is absent or has no `design` key, `design` behaves as before.
- **FS-004.3.8** For each folder that `docs/features/spec-tool.json` lists in `"spec_dirs"`, `spec_tool.py index` prints an `Other spec folders:` section with the path and first heading of each Markdown file in that folder or its subfolders. When the file is absent or has no `spec_dirs` key, and the repository root has a `specs/` folder, `index` prints a line saying to add it to `spec_dirs`.
- **FS-004.3.9** Every prompt that `spec_tool.py plan` prints writes its commands as `ST <command>`, and has one line, in the form ``ST is `python <feature-spec plugin>/scripts/spec_tool.py`. Where this prompt was printed: `python "<path>"`.``, where `<path>` is the absolute POSIX path of the `spec_tool.py` that printed it.
- **FS-004.3.10** `spec_tool.py coverage FS-NNN` prints each active acceptance criterion of the spec and of its descendants whose ID matches `(?<![\w.])<ID>(?![\w]|\.\d)` in no test file, that is, no file that `git ls-files --cached --others --exclude-standard` lists outside `docs/` and whose path has a component containing `test`, in any case. A criterion whose text contains `manual check` is printed as manual, not as missing. It exits non-zero when one is missing.
  > Deprecated by [FS-004.3.17](FS-004-feature-spec-0-5-0-fixes-from-the-field-report.md) on 2026-12-12.
- **FS-004.3.11** `spec_tool.py ship FS-NNN` changes no file, releases no claim, pushes nothing, and exits non-zero with the missing criteria when `coverage` (FS-004.3.10) reports one missing.
- **FS-004.3.12** `spec_tool.py claim` prints `warning: claimed but not in section 4: <files>` and `warning: in section 4 but not claimed: <files>`, comparing the claimed files with the paths section 4 names as code, and claims anyway.
- **FS-004.3.13** `spec_tool.py amend FS-NNN.<s>.<n> "<text>" --reason "<reason>"`, for a spec of any status, adds the text as a new item in the same section with the rules of FS-001.3.7, marks the old item deprecated by it, appends `- <date>: <old ID> replaced by <new ID>: <reason>.` to the spec's changelog, prints the new ID, and then prints every line `check` reports for the spec. When adding or deprecating would fail, it changes no file and exits non-zero.
- **FS-004.3.14** `spec_tool.py new --prompt-file -` reads the prompt from standard input.
- **FS-004.3.15** When the repository root holds a markdownlint config (`.markdownlint*` or `.markdownlint-cli2.*`, but not a name ending in `ignore`), a pymarkdown config (`.pymarkdown*`), or a `[tool.pymarkdown]` table in `pyproject.toml`, and that file does not already contain `front_matter_title` or `front-matter`, `spec_tool.py new` prints a warning that names the file and says that the documents it writes start with YAML front matter. For a pymarkdown config it advises enabling `extensions.front-matter.enabled`. For a markdownlint config it advises setting MD025's `front_matter_title` to `""`.
- **FS-004.3.16** `spec_tool.py check --reindex` rewrites `docs/features/index.md` and `docs/features/prompts/index.md` before it checks, and neither creates nor changes `docs/index.md`. The edit hook runs `check --reindex` on the edited file, so a changed `description` does not block the edit.
- **FS-004.3.17** `spec_tool.py coverage FS-NNN` prints each active acceptance criterion of the spec and of its descendants whose ID matches `(?<![\w.])<ID>(?![\w]|\.\d)` in no test file, that is, no file that `git ls-files --cached --others --exclude-standard` lists outside `docs/` and whose path has a part that is `__tests__`, or that holds `test`, `tests`, or `spec` at its start or end or between `.`, `_`, or `-`, in any case. A criterion whose text contains `manual check` is printed as manual, not as missing. It exits non-zero when one is missing.
  > Deprecated by [FS-004.3.19](FS-004-feature-spec-0-5-0-fixes-from-the-field-report.md) on 2026-12-12.
- **FS-004.3.18** When `docs/features/spec-tool.json` gives `design` a value that is not a string, or `spec_dirs` a value that is not a list of strings, `spec_tool.py design` and `spec_tool.py index` exit non-zero with a message that names the key.
- **FS-004.3.19** `spec_tool.py coverage FS-NNN` prints each active acceptance criterion of the spec and of its descendants whose ID matches `(?<![\w.])<ID>(?![\w]|\.\d)` after a comment marker (`#`, `//`, `--`, or `/*`) on the same line, in no test file, that is, no file that `git ls-files --cached --others --exclude-standard` lists outside `docs/` and whose path has a part that is `__tests__`, or that holds `test`, `tests`, or `spec` at its start or end or between `.`, `_`, or `-`, in any case. A criterion whose text contains `manual check` is printed as manual, not as missing. It exits non-zero when one is missing.

## 4. Design

Files this work edits:

- `src/feature-spec/scripts/spec_tool.py`
- `src/feature-spec/hooks.yaml`
- `src/feature-spec/skills/write-spec/SKILL.md`
- `src/feature-spec/skills/plan-spec/SKILL.md`
- `src/feature-spec/agents/spec-reviewer.md`
- `src/feature-spec/plugin.yaml`
- `tests/test_spec_tool.py`
- `./CHANGELOG.md`
- Generated output from `scripts/build.py`.

**Announcements (FS-004.3.1 to FS-004.3.3, FS-004.3.6).** `new` returns the lines it prints instead of only paths. `write` reports whether the content changed. `ensure_union_merge` and `reindex` return the paths they changed, so an unchanged index is not listed. The branch is created with `git switch -c`, which carries uncommitted changes along. A detached `HEAD` is not the default branch.

**Lint (FS-004.3.4).** The warning is advice. `new` does not edit another tool's config.

**Hook (FS-004.3.5).** `reindex` writes only the two indexes under `docs/features/` and `docs/index.md`, which the agent would otherwise write with the next command. The hook stays offline.

**Settings (FS-004.3.7, FS-004.3.8).** `docs/features/spec-tool.json` is plain JSON with two optional keys, `design` and `spec_dirs`, read with the standard library. It is committed and holds no credentials. Paths in it are relative to the repository root, so it carries no user name or machine path. `reindex` and `check` do not read it. `write-spec` asks about the design repository only when the key is absent, and records the answer in the file. `spec-reviewer` reads the files under `Other spec folders:` that bear on the spec.

**Portable commands (FS-004.3.9).** This replaces FS-001.3.1. The resolve line keeps a fresh session able to find the tool, which is the reason for FS-001.3.1, and a committed plan stays valid on another machine.

**Coverage (FS-004.3.10, FS-004.3.11).** The convention is that a test names the criterion ID it verifies in a comment, for example `# FS-NNN.6.1`, so an ID in test data does not count. The plan prompt and the skills state it, always with the `FS-NNN` placeholder. `coverage` scans only test files, so the spec, the skills, the generated `plugins/` copy, and changelog lines that cite an ID do not count. Untracked files count, so tests written but not yet committed count. A criterion that FS-001's specs mark as "A manual check" stays shippable. `ship` stays in the last pull request, so `main` never holds a merged feature as `approved`. After that, `amend` changes the spec.

**Amend (FS-004.3.13).** It composes FS-001's `add` and `deprecate`. The new item did not exist at the base, so the immutable-text rule of FS-003.3.8, which compares items that exist at the base, does not apply to it. When the new item is a requirement, `check` then reports that it has no criterion, and the agent adds one with `add` or `amend`.

## 5. Security and reliability

- No new network call. `new`, `claim`, and `ship` talk to `origin` as before, and now say what they push.
- The hook still runs only this plugin's local tool, makes no network call, and reads no secret. It now writes the index files `reindex` writes.
- `spec-tool.json` holds no credentials and, by the relative-path rule, no machine path.
- `new` checks the branch before writing any file, so a refused branch leaves the working tree unchanged. The reserved ID stays reserved and is printed, so it is not lost.
- `amend` and `ship` change no file when their checks fail.

## 6. Acceptance criteria

- **FS-004.6.1** Verifies FS-004.3.1. A test runs `new` on `main` in a repository with a bare `origin`, and asserts that the current branch is then `feat/fs-001-<slug>`, that the spec file exists, and that the output has the `switched to new branch` line. A second test creates that branch first, and asserts a non-zero exit, a message naming the branch and `FS-001`, and no spec file.
- **FS-004.6.2** Verifies FS-004.3.2. A test runs `new` with two titles and asserts that the output has a `reserved ... on origin` line for each ID, and that both refs exist on the bare `origin`.
- **FS-004.6.3** Verifies FS-004.3.3. A test runs `new` in a fresh repository and asserts that the output names the spec, the prompt log, both indexes, `.gitattributes` with the union-merge reason, and `docs/index.md`. A second `new` in the same repository does not list `.gitattributes`.
- **FS-004.6.4** Verifies FS-004.3.4. A test with a `.pymarkdown.json`, and another with `[tool.pymarkdown]` in `pyproject.toml`, asserts that `new` prints the warning with the file name and the pymarkdown setting. A test with a `.markdownlint.json` asserts the MD025 setting. A repository with neither gets no warning.
  > Deprecated by [FS-004.6.15](FS-004-feature-spec-0-5-0-fixes-from-the-field-report.md) on 2026-12-12.
- **FS-004.6.5** Verifies FS-004.3.5. A test changes a spec's `description`, runs `check --reindex` on the file, and asserts exit 0 and the new description in `docs/features/index.md`. A test asserts that the edit hook's command in `hooks.yaml` passes `--reindex`.
  > Deprecated by [FS-004.6.16](FS-004-feature-spec-0-5-0-fixes-from-the-field-report.md) on 2026-12-12.
- **FS-004.6.6** Verifies FS-004.3.6. A test claims an approved spec whose section 4 names exactly the claimed files, and asserts that the output is only the `claimed ... at refs/feature-specs/claims/...` line with the branch and the files.
- **FS-004.6.7** Verifies FS-004.3.7. A test asserts that `design` prints the `recorded in` line with `"design": "none"`, uses a sibling folder given as `"../acme-design"`, and finds the sibling by name when the file is absent.
- **FS-004.6.8** Verifies FS-004.3.8. A test with `"spec_dirs": ["specs"]` and a `specs/routing.md` and a `specs/old/plan.md` asserts that `index` lists both paths and first headings. Without the file, `index` prints the hint to add `specs`.
- **FS-004.6.9** Verifies FS-004.3.9. A test asserts that a `plan` prompt contains `ST claims`, `ST claim`, `ST release`, `ST check`, and `ST ship`, has one line that defines `ST` with the absolute POSIX path of `spec_tool.py`, and contains that path only once.
- **FS-004.6.10** Verifies FS-004.3.10. A test with criteria `.6.1`, `.6.2`, `.6.10`, and a manual-check `.6.3`, and a tracked `tests/test_a.py` that names `.6.1` and `.6.10`, asserts that `coverage` reports `.6.2` missing and `.6.3` manual and exits non-zero. A mention of `.6.2` in `docs/` or in `CHANGELOG.md` does not count. Once an untracked test file names `.6.2`, it exits 0.
  > Deprecated by [FS-004.6.17](FS-004-feature-spec-0-5-0-fixes-from-the-field-report.md) on 2026-12-12.
- **FS-004.6.11** Verifies FS-004.3.11. A test asserts that `ship` exits non-zero, names the missing criterion, changes no file, and leaves the spec's claim ref on `origin` while coverage is incomplete, and ships once it is complete.
- **FS-004.6.12** Verifies FS-004.3.12. A test claims `tests/test_x.py` for a spec whose section 4 names `app/main.py`, and asserts both warnings and that the claim ref exists on `origin`.
- **FS-004.6.13** Verifies FS-004.3.13. A test amends a requirement of an `implemented` spec, and asserts that the new item has the next number, that the old one has a `Deprecated by` marker, that the changelog ends with the `replaced by` line and the reason, and that the output names the new requirement as having no criterion. Amending an ID that does not exist exits non-zero and changes no file.
- **FS-004.6.14** Verifies FS-004.3.14. A test runs `main(["new", "--title", "T", "--prompt-file", "-"])` with the prompt on standard input, and asserts that the prompt log holds it verbatim.
- **FS-004.6.15** Verifies FS-004.3.15. A test with a `.pymarkdown.json`, and another with `[tool.pymarkdown]` in `pyproject.toml`, asserts that `new` prints the warning with the file name and the pymarkdown setting. A test with a `.markdownlint.json` asserts the MD025 setting. A repository with neither, or with only a `.markdownlintignore` and a `.markdownlint.json` that already sets `front_matter_title`, gets no warning.
- **FS-004.6.16** Verifies FS-004.3.16. A test deletes `docs/index.md`, changes a spec's `description`, runs `check --reindex` on the file, and asserts exit 0, the new description in `docs/features/index.md`, and that `docs/index.md` is still absent. A test asserts that the edit hook's command in `hooks.yaml` passes `--reindex`.
- **FS-004.6.17** Verifies FS-004.3.17. A test with criteria `.6.1`, `.6.2`, `.6.10`, and a manual-check `.6.3`, and a tracked `tests/test_a.py` that names `.6.1` and `.6.10`, asserts that `coverage` reports `.6.2` missing and `.6.3` manual and exits non-zero. A mention of `.6.2` in `docs/`, in `CHANGELOG.md`, or in `src/latest_api.py` does not count. Once an untracked `src/App.spec.tsx` names `.6.2`, it exits 0.
  > Deprecated by [FS-004.6.19](FS-004-feature-spec-0-5-0-fixes-from-the-field-report.md) on 2026-12-12.
- **FS-004.6.18** Verifies FS-004.3.18. A test asserts that `design` refuses `{"design": true}` and that `index` refuses `{"spec_dirs": "specs"}`, each with a message that names the key.
- **FS-004.6.19** Verifies FS-004.3.19. A test with criteria `.6.1`, `.6.2`, `.6.10`, and a manual-check `.6.3`, and a tracked `tests/test_a.py` whose comments name `.6.1` and `.6.10`, asserts that `coverage` reports `.6.2` missing and `.6.3` manual and exits non-zero. A mention of `.6.2` in `docs/`, in `CHANGELOG.md`, in a comment in `src/latest_api.py`, or in a string in `tests/test_c.py` does not count. Once a comment in an untracked `src/App.spec.tsx` names `.6.2`, it exits 0.

## 7. Decomposition and dependencies

None. Every requirement edits `spec_tool.py` and its test file, so child specs could not be built in parallel without conflicts. Depends on FS-001, whose `add`, `deprecate` warning, and tool-line code this spec reuses and changes. It is built before FS-002 and FS-003, so its claim tests use `claim` without `--plan`. FS-002 adds `--plan` and updates them.

## 8. Open questions

None.

## 9. Deprecations

- FS-001.3.1 and FS-001.6.1, by FS-004.3.9 and FS-004.6.9: an absolute path in every command breaks after a plugin update, on another machine, and in a committed plan. Prompts now name the tool `ST` and give the local path once.
- FS-004.3.4, FS-004.3.5, FS-004.3.10 and their criteria FS-004.6.4, FS-004.6.5, FS-004.6.10, by FS-004.3.15 to FS-004.3.17 and FS-004.6.15 to FS-004.6.17: findings of the code review after 0.5.0. The lint warning skips ignore files and configs that already allow front matter, the edit hook no longer recreates `docs/index.md`, and coverage counts `.spec.` files and not names like `latest`.
- FS-004.3.17 and FS-004.6.17, by FS-004.3.19 and FS-004.6.19 (repository audit): coverage counts an ID only in a comment, so test data such as fixture IDs does not pass for a real criterion.

## 10. Changelog

- 2026-12-11: created.
- 2026-12-11: approved.
- 2026-12-11: implemented.
- 2026-12-12: FS-004.3.4 replaced by FS-004.3.15: review: no warning for an ignore file or a config that already allows front matter.
- 2026-12-12: FS-004.3.5 replaced by FS-004.3.16: review: the edit hook must not recreate a deleted docs/index.md.
- 2026-12-12: FS-004.3.10 replaced by FS-004.3.17: review: count App.spec.tsx as a test and latest_api.py as not.
- 2026-12-12: FS-004.6.4 replaced by FS-004.6.15: review: verifies FS-004.3.15.
- 2026-12-12: FS-004.6.5 replaced by FS-004.6.16: review: verifies FS-004.3.16.
- 2026-12-12: FS-004.6.10 replaced by FS-004.6.17: review: verifies FS-004.3.17.
- 2026-12-12: FS-004.3.18 and FS-004.6.18 added: review: settings values are type-checked.
- 2026-12-12: FS-004.3.17 replaced by FS-004.3.19: audit: an ID in test data is not a test.
- 2026-12-12: FS-004.6.17 replaced by FS-004.6.19: audit: verifies FS-004.3.19.
