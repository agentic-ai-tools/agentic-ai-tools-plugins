---
type: Capability
title: "Compact specs and archive deprecated parts"
description: "Lets an agent remove superseded specs, deprecated items, and the plans of implemented specs, summarize the prose that survives, and record what was removed with the commit that still holds it, so specs stay short and easy to read."
tags: [feature-spec]
x-fs-id: FS-003
x-fs-status: approved
x-fs-repo: agentic-ai-tools-plugins
x-fs-requirement: "ADR-029"
x-fs-parent: ""
x-fs-depends-on: [FS-002]
x-fs-deprecates: []
x-fs-created: "2026-12-04"
---

# FS-003 Compact specs and archive deprecated parts

Original prompt: [FS-003 prompt](prompts/FS-003.md).

## 1. Context

Specs are append-only by design. A wrong item is deprecated, never deleted, so a cited ID always resolves. After a few days of use, one service repository held about 20 specs. Many of their items were deprecated by contract upgrades, and their changelogs and deprecation sections were long. Agents read every one of them through `ST index` and the reviewer, so the dead text cost context and attention in every session.

This spec adds a way to remove that text without losing it. Git keeps the old version. An archive file records what was removed and which commit holds it, and the tool keeps counting removed IDs so they are never reused.

The user's decision: compaction summarizes prose only. Requirement and acceptance criterion text stays word for word, because tests and other specs cite those IDs.

## 2. Scope

### In scope

- A new `spec_tool.py archive` command for superseded specs, deprecated items, and the plans of implemented specs.
- An archive file, `docs/features/archive.md`.
- Archived IDs counting as existing in `check`, `add`, and the ID allocator.
- A `check --base` rule that keeps the item text of approved and implemented specs unchanged.
- A new `compact-spec` skill that archives, then summarizes the prose sections that survive.

### Out of scope

- Rewording requirements or acceptance criteria.
- Squashing or rewriting git history. Old text stays reachable through the commit in the archive.
- Compacting prompt logs of specs that are not archived.

## 3. Requirements

- **FS-003.3.1** `spec_tool.py archive FS-NNN` removes a `superseded` spec's file, its plan file if one exists, its prompt log unless another spec that remains links to that log, and its index lines. It records the spec in `docs/features/archive.md` (FS-003.3.10).
- **FS-003.3.2** `spec_tool.py archive FS-NNN.<s>.<n>` removes a deprecated item, its continuation lines, and its `Deprecated by` marker from its spec, and records the item and every item that deprecates it in the archive file.
- **FS-003.3.3** `spec_tool.py archive FS-NNN` on an `implemented` spec removes `docs/features/plans/FS-NNN.md`, records the plan path in the archive file, and removes nothing else.
- **FS-003.3.4** `spec_tool.py archive` with no ID archives every target that FS-003.3.1 to FS-003.3.3 allow and FS-003.3.5 does not refuse, prints each ID or path it archived, and exits 0 when there is nothing to archive.
- **FS-003.3.5** `spec_tool.py archive` changes no file and exits non-zero with every reason when any of these holds: `HEAD` is not reachable from `origin/main`; a target file, the archive file, an index, or a plan file has uncommitted changes; a named target is not superseded, deprecated, or implemented with a plan; a spec that remains names a target spec in `x-fs-parent` or `x-fs-depends-on`; or a deprecated item has a deprecating spec that is not `approved` or `implemented` in `origin/main`.
- **FS-003.3.6** `spec_tool.py check` accepts a reference to an ID that the archive file lists, in the body and in `x-fs-deprecates`, and still reports a reference to an ID that no spec and no archive entry has.
- **FS-003.3.7** `spec_tool.py add` and `spec_tool.py new` never allocate an ID that the archive file lists.
- **FS-003.3.8** `spec_tool.py check --base <ref>` reports each active requirement or acceptance criterion whose text differs from `<ref>` in a spec that is `approved` or `implemented` at `<ref>`. Like the version check of FS-001.3.6, it applies by status. `approve` (FS-001.3.2) does not run it, because `approve` has no base.
- **FS-003.3.9** The `compact-spec` skill runs `archive` once, on a new branch from `origin/main`, then edits sections 1, 2, 4, 5, 9, and 10 of the specs that remain, and changes no frontmatter field, no section 8, and no line of an active item. After it, section 9 lists only deprecations whose new item is still active, and section 10 holds only the `created`, `approved`, `implemented`, and one `compacted` line. It ends with `check --base origin/main` passing, and opens one pull request that lists every archived ID and path.
- **FS-003.3.10** `archive` creates `docs/features/archive.md` when it does not exist, and appends one `## <date>` heading per run with one line per target in the form `- <target> <kind>[ by <IDs>][ "<title>" items <IDs>]; last version at <40-hex hash>`. The kind is `superseded`, `deprecated`, or `plan`, and the hash is `HEAD`'s, the same for every line of the run.
- **FS-003.3.11** `spec_tool.py check --base <ref>` does not report the deletion of an item, a spec file, or a plan file that the archive file in the working tree lists.

## 4. Design

Files this work edits:

- `src/feature-spec/scripts/spec_tool.py`
- `src/feature-spec/skills/compact-spec/SKILL.md`, new.
- `src/feature-spec/skills/write-spec/SKILL.md`
- `src/feature-spec/plugin.yaml`
- `tests/test_spec_tool.py`
- `./CHANGELOG.md`
- Generated output from `scripts/build.py`.

**Archive file (FS-003.3.10).** `docs/features/archive.md` is an OKF document with `type: Reference`, the title `Archived feature spec parts`, and a one-sentence description. `reindex` lists it in `docs/features/index.md`, and `check` validates it like the other OKF files. The tool parses IDs and paths back from its lines, so the line grammar is fixed, for example `- FS-NNN superseded "Old title" items FS-NNN.3.1, FS-NNN.6.1; last version at <hash>`, `- FS-NNN.3.2 deprecated by FS-MMM.3.1, FS-KKK.3.4; last version at <hash>`, and `- docs/features/plans/FS-NNN.md plan; last version at <hash>`. `git show <hash>:<path>` recovers any removed text.

**Commit hash (FS-003.3.5, FS-003.3.10).** The hash must survive a squash merge, so `archive` runs before any commit on the compaction branch, while `HEAD` is still a commit on `main`, and refuses otherwise. One run archives everything, so every line shares one hash, and a second run on the same branch is refused until the pull request merges. That is why `compact-spec` runs `archive` once.

**Prompt logs (FS-003.3.1).** A spec links to a prompt log with a markdown link to `prompts/FS-NNN.md`. Child specs link to their parent's log. A log stays while any remaining spec links to it.

**Dependents (FS-003.3.5).** A superseded parent is archived only together with its children, or after them, so no remaining spec names an archived one in `x-fs-parent` or `x-fs-depends-on`. `archive` with no ID takes whole families of superseded specs in one run.

**Known IDs (FS-003.3.6, FS-003.3.7, FS-003.3.11).** `check` adds the archive's IDs to its known references, and `check --base` skips deletions that the archive lists. The highest item number in a section counts archived items, and the allocator counts archived spec numbers next to the reservations on `origin`. A deprecated criterion already counts for no requirement, so archiving it cannot leave a requirement without a criterion.

**Immutable items (FS-003.3.8).** This extends `check --base`. Deprecation markers, archived items, and status lines are not item text, so deprecating, archiving, and shipping still pass. A draft spec's items may still be rewritten until it is approved, as write-spec allows today.

**compact-spec skill (FS-003.3.9).** Steps: cut a branch from `origin/main`, run `ST archive`, and show the user what it removed. For each remaining spec, shorten the prose sections: background that the design repository already holds becomes a citation, section 9 drops deprecations whose new item is archived, and section 10 collapses to the lines FS-003.3.9 names. Run `ST check --base origin/main`, then open one pull request. The skill never touches sections 3, 6, and 8, frontmatter, or another repository. write-spec points to it when `ST index` lists many deprecated items.

## 5. Security and reliability

- No text is lost. Every removal is recorded with a commit on `main`, which a squash merge cannot discard, and the pull request shows every removed line for review.
- A removed ID can never be reused, so an old commit message, test name, or document that cites it never points to different text.
- A deprecated item is archived only after its replacement is approved on `main`, so a draft replacement that is later dropped cannot leave a gap.
- `archive` needs no network beyond the local `origin/main`. The edit hook still runs only `check`.

## 6. Acceptance criteria

- **FS-003.6.1** Verifies FS-003.3.1, FS-003.3.10. A test archives a superseded spec that has a plan file, and asserts that the spec, plan, prompt log, and index lines are gone, and that `archive.md` exists with one dated heading and one `superseded` line that holds the title, the item IDs, and the hash of `HEAD`. A second test archives a superseded parent and its child together, and asserts that one prompt log is removed once neither remains.
- **FS-003.6.2** Verifies FS-003.3.2. A test archives a deprecated item that runs over two lines and was deprecated by two items, and asserts that both lines and its marker are gone, that the archive line names both deprecating items, and that `check` passes.
- **FS-003.6.3** Verifies FS-003.3.3. A test archives an implemented spec that has a plan, and asserts that the plan file is gone, that the spec file is unchanged, and that the archive has a `plan` line for the path.
- **FS-003.6.4** Verifies FS-003.3.4. In a fixture with one superseded spec, one deprecated item, and one implemented spec with a plan, a test runs `archive` with no ID and asserts that all three are archived and printed under one hash. A second run in a clean fixture with nothing to archive exits 0.
- **FS-003.6.5** Verifies FS-003.3.5. A test asserts that `archive` exits non-zero and changes no file in each case: an active item, an approved spec, a superseded spec with uncommitted edits, `HEAD` one commit ahead of `origin/main`, a superseded parent whose child remains, and a deprecated item whose replacement is `draft` in `origin/main`.
- **FS-003.6.6** Verifies FS-003.3.6. After archiving an item, a test asserts that `check` passes for a spec that cites it and for an `x-fs-deprecates` entry that names it, and still reports a reference to an ID that no spec and no archive entry has.
- **FS-003.6.7** Verifies FS-003.3.7. A test archives the highest-numbered criterion of a spec, then runs `add` on section 6, and asserts that the new ID is one higher than the archived one.
- **FS-003.6.8** Verifies FS-003.3.8. A test changes one word of a requirement in a spec that is approved at the base, and asserts that `check --base` reports it. A second test changes one word in a spec that is draft at the base, and asserts that it passes.
- **FS-003.6.9** Verifies FS-003.3.9. A manual check: run `compact-spec` in a copy of a repository with deprecated items. Its pull request lists every archived ID and path. `git diff` shows no change to an active item line, a section 8, or a frontmatter field. Each section 10 holds only the lines FS-003.3.9 names, and `check --base origin/main` passes.
- **FS-003.6.10** Verifies FS-003.3.11. A test archives an item and a spec on a branch, commits, and asserts that `check --base main` reports no deletion for them, and still reports an item deleted by hand.

## 7. Decomposition and dependencies

Depends on FS-002, which adds the plan files that `archive` removes, and through it on FS-001, which adds `add`.

## 8. Open questions

None.

## 9. Deprecations

None.

## 10. Changelog

- 2026-12-04: created.
- 2026-12-04: approved.
