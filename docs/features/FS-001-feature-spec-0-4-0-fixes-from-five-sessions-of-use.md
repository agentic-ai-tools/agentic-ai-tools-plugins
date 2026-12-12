---
type: Capability
title: "feature-spec 0.4.0: fixes from five sessions of use"
description: "Fixes the feature-spec plugin's friction seen in five sessions of real use: a findable tool path, an approve command, approval and claim gates, stale-claim cleanup, contract versions kept out of items, safe item insertion, and a stop when a prompt spans repositories."
tags: [feature-spec]
x-fs-id: FS-001
x-fs-status: implemented
x-fs-repo: agentic-ai-tools-plugins
x-fs-requirement: "ADR-029"
x-fs-parent: ""
x-fs-depends-on: []
x-fs-deprecates: [FS-001.3.4, FS-001.6.4]
x-fs-created: "2026-12-04"
---

# FS-001 feature-spec 0.4.0: fixes from five sessions of use

Original prompt: [FS-001 prompt](prompts/FS-001.md).

## 1. Context

The `feature-spec` plugin (0.3.0) was used for five sessions to build one product across a contracts repository, a model service, an API, a portal, and an end-to-end test repository. About 25 specs were written, reviewed, planned, claimed, and shipped. The plugin did its core job: IDs never collided, the reviewer caught real contradictions, and `check` kept specs well formed. These problems cost time in every session:

- **The tool could not be found.** Agents called `spec_tool.py` from four different paths: the plugin cache, the marketplace checkout, this repository's `plugins/` folder, and wrong relative paths. After a context compaction, or in an implementation session where no skill was loaded, they searched the disk for it. Several calls failed with "No such file or directory".
- **Approval is a hand edit.** Every approval was a `sed` on `x-fs-status` and on the changelog line, once per spec and once per child.
- **Nothing stops building an unapproved spec.** A spec pull request merged while its spec was still `draft`, and the implementation followed. The agent had to ask to approve and implement in one pull request after the fact.
- **Claims go stale.** Claims stayed on `origin` after their pull requests merged. Later sessions found `OVERLAP` lines against implemented specs and had to ask the user before releasing them.
- **Contract versions in items cause deprecation cascades.** Requirements such as "responses validate against contracts v0.5.0" or "every fixture is at schema version 3" were written into items. Each contracts release then made the reviewer report about ten `CONTRADICTS` findings across older specs, each one a user question and a deprecation, though nothing had changed but the pinned version.
- **Items were inserted by hand.** Agents added criteria with ad hoc Python edits. One edit put two criteria on the same line, and `check` then reported a missing item.
- **Deprecation broke an unrelated spec.** Deprecating an old acceptance criterion left the old spec's requirement with no criterion. `check` failed later, in a different branch, on a spec nobody was editing.
- **Specs cited other repositories' specs.** A spec cited an item ID from another repository. `check` reported that the reference does not exist, which did not say what to do instead.
- **Features that span repositories were handled as several unconnected specs.** One prompt became four or five specs in four or five repositories, with the build order across them worked out by hand. The user's decision: a change with impact on more than one repository is a design change. It belongs in the design repository (ADRs, product requirements, architecture), handled by a separate plugin. Each repository's feature spec stays limited to that repository.

The plugin's design is ADR-029 and the plugin catalog in the design bundle. This spec changes only the `feature-spec` plugin.

## 2. Scope

### In scope

- `spec_tool.py`: new `approve` and `add` commands. Changes to `plan`, `claim`, `claims`, `ship`, `deprecate`, and `check`.
- The `write-spec` and `plan-spec` skills, the spec template, and the `spec-reviewer` agent.
- Tests for every changed command, the plugin version (0.4.0), and the changelog.

### Out of scope

- A plugin that turns a multi-repository change into design changes (ADRs, product requirements, architecture) in the design repository. That is a later spec in this repository.
- Planning or ordering work across repositories. Each repository's specs are planned on their own once the design change is merged.
- Platform problems seen in the sessions that the plugin does not cause: long heredocs in Git Bash (already listed under known issues), `gh` token scopes, and ruff line length.

## 3. Requirements

- **FS-001.3.1** Each prompt that `spec_tool.py plan` prints names the tool as `python "<path>"`, where `<path>` is the absolute POSIX path of the `spec_tool.py` that printed it, in its `claims`, `claim`, and `release` commands and in a line that gives the `check` and `ship` commands for the spec.
  > Deprecated by [FS-004.3.9](FS-004-feature-spec-0-5-0-fixes-from-the-field-report.md) on 2026-12-11.
- **FS-001.3.2** `spec_tool.py approve FS-NNN` sets `x-fs-status` from `draft` to `approved` in the spec and in each of its descendant specs, and adds a changelog line `- <date>: approved.` to each. It first runs, on those specs only, every check that `check` runs on an approved spec, the version check of FS-001.3.6 included. If one of them fails, or a spec in the set is not `draft`, it changes no file and exits non-zero with every problem found.
- **FS-001.3.3** `spec_tool.py claim FS-NNN` refuses, exits non-zero, and pushes no ref, when the spec's `x-fs-status` is not `approved`.
- **FS-001.3.4** `spec_tool.py claims` prints `STALE` at the start of each claim whose spec is `implemented` or `superseded` in `origin/main`, and leaves stale claims out of its `OVERLAP` lines.
  > Deprecated by [FS-001.3.11](FS-001-feature-spec-0-4-0-fixes-from-five-sessions-of-use.md) on 2026-12-12.
- **FS-001.3.5** `spec_tool.py ship FS-NNN` releases the claims that exist on `origin` for the spec and for each of its descendants. When there are none it still exits 0. When a release fails it keeps the status change, prints the error, and exits 0.
- **FS-001.3.6** `spec_tool.py check` reports each active requirement or acceptance criterion in a `draft` spec whose text contains, as a whole word with or without a leading `v`, a version that the spec's `x-fs-depends-on` gives for a repository, and says to name the version only in `x-fs-depends-on`.
- **FS-001.3.7** `spec_tool.py add FS-NNN <section> "<text>"` appends `- **FS-NNN.<section>.<n>** <text>` as a new line after the last line of the section's item list, or after the section heading when the section has no item, where `n` is one more than the highest number used in that section, deprecated items included, and prints the new ID. It changes no file and exits non-zero when the spec does not exist, when the section is not 3 or 6, when the text holds a line break, or when text for section 6 cites no requirement of the spec or of its descendants.
- **FS-001.3.8** `spec_tool.py deprecate` prints `<spec file>: requirement <id> now has no acceptance criterion; deprecate it too or add a criterion` for each active requirement in the old item's spec that had a criterion before the deprecation and has none after it.
- **FS-001.3.9** When `check` finds a reference whose spec number (`FS-NNN`) exists in no spec of this repository, its message adds: cite the design or contract file as `` `<repo>:path` ``, not another repository's spec.
- **FS-001.3.10** Before `spec_tool.py new`, the `write-spec` skill stops when the prompt would edit files in more than one repository, or would change a contract that other repositories consume, and tells the user that this is a design change to make in the design repository first. Adopting a release that another repository has already published is not such a change. The skill continues, with this repository's part only, once the user confirms that the design change is merged or that the work is limited to this repository.
- **FS-001.3.11** `spec_tool.py claims` prints `STALE` at the start of each claim whose spec is `implemented` or `superseded` on origin's default branch, which is `origin/HEAD`'s target or else `main`, and leaves stale claims out of its `OVERLAP` lines.

## 4. Design

Files this work edits:

- `src/feature-spec/scripts/spec_tool.py`
- `src/feature-spec/skills/write-spec/SKILL.md`
- `src/feature-spec/skills/write-spec/template.md`
- `src/feature-spec/skills/plan-spec/SKILL.md`
- `src/feature-spec/agents/spec-reviewer.md`
- `src/feature-spec/plugin.yaml`
- `tests/test_spec_tool.py`
- `./CHANGELOG.md`
- `plugins/feature-spec/`, `.claude-plugin/marketplace.json`, and `.cursor-plugin/marketplace.json`, regenerated by `scripts/build.py`, never edited by hand.

`spec_tool.py`:

- **Tool path (FS-001.3.1).** `plan_prompt` already puts the absolute path in the claim line. It adds a line: "Check the spec with `<tool> check`. In the last pull request for the feature, once every acceptance criterion has a passing test, run `<tool> ship <root spec>`." An implementation session then has every command it needs without loading a skill. Both skills say: resolve the path once from the skill's base directory, run every command with it, and write it into any handoff note, because a context summary drops the base directory.
- **`approve` (FS-001.3.2).** Collects the family with the walk `ship` uses (`is_under`). It runs `check_spec` on copies of the family's specs with the status set to `approved`, so the leftover-placeholder and open-questions rules apply, and filters the result to the family. An unrelated spec's problem does not block approval. A child can be approved alone. Then it rewrites the status and changelog lines. write-spec step 11 runs `ST approve` once the user says so, instead of editing the field.
- **`claim` gate (FS-001.3.3).** Reads the spec's status in the working tree before pushing the ref.
- **`claims` staleness (FS-001.3.4).** The status comes from `git show origin/main:<spec file>` after the fetch `claims` already does. A claim on a spec that `origin/main` does not have is not stale. The status, not the branch, decides, so squash merges, unpushed branches, and claims made on `main` all behave the same way. `plan-spec` tells the agent to ask the user before releasing a `STALE` claim, as today.
- **`ship` release (FS-001.3.5).** After writing the files, runs `git ls-remote origin refs/feature-specs/claims/*` and releases only the family's refs that exist, because a push that deletes a missing ref fails. A failed release does not fail `ship`: once the pull request merges, `claims` reports the claim `STALE`.
- **Version check (FS-001.3.6).** For each `<repo>@<version>` in `x-fs-depends-on`, matches the version with and without a leading `v` against `(?<![\w.])<version>(?![\w.])` in the text of active items in sections 3 and 6, code spans included. A repository listed with two versions checks both. Only `draft` specs are checked, so approved and implemented specs in existing repositories keep passing. The change is not breaking, and 0.4.0 is a minor version. The template and write-spec step 6 say: write "the contracts release this spec depends on", and keep the version in `x-fs-depends-on`. Moving to a new release then changes one frontmatter line, not the items.
- **`add` (FS-001.3.7).** Uses the existing item parser to find the highest number and the last line of the item list, a continuation line included. It validates before writing, and the edit hook runs `check` afterwards. write-spec step 6 says to add items with `ST add`.
- **`deprecate` warning (FS-001.3.8).** Computes the old spec's covered requirements, with the logic `check` uses, before and after writing the marker, and prints the difference. It is a warning, so the deprecation still succeeds.
- **Reference message (FS-001.3.9).** A typo in an item number of a spec that exists keeps today's message.

Skills and agents:

- `write-spec` gains a step 0 for FS-001.3.10. Until the design plugin exists, the user makes the design change by hand. The rule "Never cite a spec ID from another repository; cite the design or contract file" joins step 6.
- `spec-reviewer`: a new item that only depends on a newer release of a repository in `x-fs-depends-on` does not contradict an older item that depended on an earlier release. Report `CONTRADICTS` only when behaviour changes. An older item that names a version in its text is reported as `OVERLAPS`, not `CONTRADICTS`.
- `plan-spec` lists `ST approve` and the `STALE` handling under shared work claims.

## 5. Security and reliability

- The edit hook still runs only `check`, which stays offline. The version check (FS-001.3.6) reads only the spec file. There is no new hook.
- `claims`, `claim`, `release`, and `ship` already talk to `origin`. They run only when an agent or person calls them, never from a hook. A claim ref holds only spec, branch, files, and date, as before: no user name or host name.
- `approve` and `add` write only spec files under `docs/features/`, and change no file when their own checks fail.
- A release that fails in `ship` leaves a claim that `claims` reports as `STALE` once the pull request merges, so nothing is lost silently.

## 6. Acceptance criteria

- **FS-001.6.1** Verifies FS-001.3.1. A test runs `plan` on a fixture repository and asserts that the prompt contains `python "<absolute POSIX path of spec_tool.py>"` followed by each of `claims`, `claim`, `release`, `check`, and `ship`.
  > Deprecated by [FS-004.6.9](FS-004-feature-spec-0-5-0-fixes-from-the-field-report.md) on 2026-12-11.
- **FS-001.6.2** Verifies FS-001.3.2. A test approves a draft parent with a child and a grandchild, and asserts that all three are `approved` with an `approved.` changelog line. A second test leaves a template placeholder in the grandchild and asserts a non-zero exit, that the output names the placeholder, and that no file changed. A third test approves a child alone and asserts that its parent stays `draft`.
- **FS-001.6.3** Verifies FS-001.3.3. A test with a local bare repository as `origin` asserts that `claim` on a `draft` spec exits non-zero and that no ref exists under `refs/feature-specs/claims/` on `origin`.
- **FS-001.6.4** Verifies FS-001.3.4. A test claims two specs that name the same file, then pushes to the bare `origin`'s `main` a commit that makes one of them `implemented`. It asserts that `claims` prints `STALE` only for that spec's claim and prints no `OVERLAP` line.
  > Deprecated by [FS-001.6.11](FS-001-feature-spec-0-4-0-fixes-from-five-sessions-of-use.md) on 2026-12-12.
- **FS-001.6.5** Verifies FS-001.3.5. A test claims a parent and its child, runs `ship` on the parent, and asserts that no claim ref is left on `origin`. A second test ships a spec with no claims and asserts exit 0.
- **FS-001.6.6** Verifies FS-001.3.6. With `acme-contracts@v0.5.0` in `x-fs-depends-on`, a test asserts that `check` reports a draft requirement naming `0.5.0` and one naming `v0.5.0`, reports none naming `10.5.0`, and reports nothing for the same text in an `approved` spec.
- **FS-001.6.7** Verifies FS-001.3.7. A test adds a criterion to section 6 of a spec whose highest criterion, `.6.4`, is deprecated and runs over two lines, and asserts that the new item is `.6.5`, on its own line after the continuation line, and that `check` passes. A second test adds criterion text that cites no requirement, and asserts a non-zero exit and an unchanged file.
- **FS-001.6.8** Verifies FS-001.3.8. A test deprecates the only criterion of a requirement in a spec that also has a requirement that was already uncovered, and asserts that the output names the first requirement and not the second.
- **FS-001.6.9** Verifies FS-001.3.9. A test asserts that a reference to a spec number no spec has gets the advice to cite the design or contract file, and that a wrong item number in an existing spec does not.
- **FS-001.6.10** Verifies FS-001.3.10. A manual check: in a fresh session, the prompt "Add a `priority` field to the case schema in the contracts repository and return it from the API" given to `write-spec` in the API repository stops before `ST new`, names the design repository, and reserves no spec ID on `origin`.
- **FS-001.6.11** Verifies FS-001.3.11. A test claims two specs that name the same file, then pushes to the bare `origin`'s `main` a commit that makes one of them `implemented`, and asserts that `claims` prints `STALE` only for that spec's claim and prints no `OVERLAP` line. A second test does the same on `master`, with `origin/HEAD` pointing to it.

## 7. Decomposition and dependencies

None. The work is one plugin, and almost every requirement edits `spec_tool.py` and its test file, so child specs could not be built in parallel without conflicts.

## 8. Open questions

None.

## 9. Deprecations

- FS-001.3.4 and FS-001.6.4, by FS-001.3.11 and FS-001.6.11 (FS-004 audit): `claims` reads origin's default branch instead of a fixed `main`, so repositories on `master` see stale claims too.

## 10. Changelog

- 2026-12-04: created.
- 2026-12-04: approved.
- 2026-12-04: implemented.
- 2026-12-12: FS-001.3.4 replaced by FS-001.3.11: audit: follow the default branch, not a fixed main.
- 2026-12-12: FS-001.6.4 replaced by FS-001.6.11: audit: verifies FS-001.3.11.
