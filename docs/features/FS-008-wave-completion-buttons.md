---
type: Capability
title: "Wave completion buttons"
description: "Lets the user, once a spec of a wave is built, verify it against its acceptance criteria, run an installed code-review skill, and move to the next wave or ship, each with one click."
tags: [feature-spec]
x-fs-id: FS-008
x-fs-status: implemented
x-fs-repo: agentic-ai-tools-plugins
x-fs-requirement: "ADR-029"
x-fs-parent: "FS-005"
x-fs-depends-on: [FS-007]
x-fs-deprecates: []
x-fs-created: "2026-12-12"
---

# FS-008 Wave completion buttons

Original prompt: [FS-008 prompt](prompts/FS-008.md).

## 1. Context

See FS-005 sections 1 and 2. FS-007 takes the user from a finished spec to plan mode. After the build of a wave, the user still has to work out how to check the result, whether to run a review, and how to start the next wave or ship. `ST plan` already orders child specs into waves, `ST coverage` lists acceptance criteria that no test names, and `ST claims` shows which specs other sessions are still building. These steps reuse those commands and the question tool from FS-007.

A build often runs in a fresh session started from a plan prompt, where the `plan-spec` skill is not loaded. So the plan prompt itself has to say to ask these questions.

## 2. Scope

### In scope

- The `plan-spec` skill: a question at the end of each spec's build with `Verify`, `Review`, and `Next wave` or `Ship`, and what each choice does.
- One line in every prompt `ST plan` prints, so a fresh session asks the same question.

### Out of scope

- Writing a review skill, or bundling one. `Review` uses one the user already has installed.
- Running the tests of another repository.
- Merging pull requests. The user merges.

## 3. Requirements

- **FS-008.3.1** When the agent finishes building a spec, that is, every step of its plan is done and the repository's tests pass, it asks one question naming the spec, with the choices `Verify`, `Review`, and `Next wave`, or `Ship` in place of `Next wave` when FS-008.3.7 allows it. `Review` is offered only when a code-review skill is available. It asks in the same way as FS-007.3.2. After `Verify` or `Review` it asks again.
- **FS-008.3.2** On `Verify`, the agent runs the repository's tests and `ST coverage <spec ID>`, and reports each active acceptance criterion of the spec as missing a test (a `missing` line), a manual check (a `manual` line), or covered (every other active criterion), with the test result. For a manual check it shows the criterion's text so the user can do it.
- **FS-008.3.3** On `Review`, the agent runs the available code-review skill on the changes of the current branch since its merge base with origin's default branch, or with the base branch the user names. When several review skills are available it prefers `ponytail-review`. It shows the findings and changes no file unless the user asks.
- **FS-008.3.4** On `Next wave`, the agent runs `ST claims` and `ST plan <top ID>`. When a spec of the same wave, other than the one just built, has a claim that `ST claims` does not mark `STALE`, it names that spec and asks `Wait` or `Continue anyway`. `Wait` prints the resume line of FS-007.3.6 and ends the turn. Otherwise it says that sessions for the next wave start once this wave's pull requests merge, and offers the specs of the next wave as FS-007.3.5 does for wave 1.
- **FS-008.3.5** On `Ship`, the agent runs `ST coverage <top ID>`. When it reports no missing criterion, the agent runs `ST ship <top ID>` on the current branch, before its pull request merges, and shows its output. Otherwise it lists the missing criteria and asks FS-008.3.1 again. `ST ship` keeps its own refusal (FS-004.3.11).
- **FS-008.3.6** Every prompt that `spec_tool.py plan` prints, the integration prompt included, has one line saying that, once the build is done, the session asks the user to choose `Verify`, `Review` (when a code-review skill is available), or `Next wave`, or `Ship` for the last wave or the integration work, and handles the answer as the `plan-spec` skill describes. The line does not repeat the tool path of FS-004.3.9.
- **FS-008.3.7** `Ship` replaces `Next wave` only when the spec just built is in the last wave of its family and its parent has no integration prompt, or when the work just built is the integration prompt, and in both cases no other spec of the family has a claim that `ST claims` does not mark `STALE`. When the spec is in the last wave but a sibling still has such a claim, `Next wave` is replaced by `Wait`, handled as in FS-008.3.4.

## 4. Design

Files this work edits:

- `src/feature-spec/skills/plan-spec/SKILL.md`
- `src/feature-spec/scripts/spec_tool.py`
- `src/feature-spec/plugin.yaml`
- `tests/test_spec_tool.py`
- `tests/test_feature_spec_skills.py`
- `./CHANGELOG.md`
- Generated output from `scripts/build.py`.

**Where the steps live.** The choices are described once, in `plan-spec`. FS-008.3.6 adds one line to `tool_lines` in `spec_tool.py`, so a session started from a pasted prompt asks the question without the skill loaded. The line names the choices and points to the skill. It sits beside the existing line that says to run `ST coverage` and `ST ship` in the last pull request, which stays as the command-level instruction. Because `tool_lines` serves every prompt, the line also reaches the integration prompt, where `Ship` is the choice that applies (FS-002.3.8 already puts the claim command there the same way).

**Which wave.** The agent finds the spec's wave, the other specs in it, whether it is the last, and whether the parent has an integration prompt, from the `ST plan <top ID>` output. `ST claims` lists claims by spec ID, so the agent matches them against those wave members. A spec with no parent is a family of one with no integration prompt, so it gets `Ship`.

**Open claims.** A claim is released by `ST release` after its pull request merges, or by `ST ship` for the whole family. `ST claims` marks a claim `STALE` once its spec is `implemented` on origin's default branch. So an open, non-stale claim on a sibling means that sibling is unfinished or its agent has not released it yet. Either way the user decides, which is why the agent asks instead of refusing. The agent's own claim is still open when its build ends and is ignored.

**Coverage.** `ST coverage` prints only `missing` and `manual` lines, so covered is every other active criterion. It scans this repository's test files only, which fits because a spec covers one repository.

**Review skill.** A skill is available when the agent's list of skills holds one whose name ends in `review`, such as `ponytail-review` or `code-review`. Nothing is installed or called over the network.

## 5. Security and reliability

- No new network call. `Next wave` reads claims from `origin` with the existing `ST claims`, and `Ship` runs the existing `ST ship`, which refuses while a criterion has no test (FS-004.3.11) and is offered only while no sibling claim is open (FS-008.3.7).
- `Review` changes no file by itself.
- Every step has the text fallback of FS-007.3.2.

## 6. Acceptance criteria

- **FS-008.6.1** Verifies FS-008.3.1. A test asserts that the `plan-spec` skill names `Verify`, `Review`, `Next wave`, and `Ship`, and says `Review` is offered only when a code-review skill is available.
- **FS-008.6.2** Verifies FS-008.3.2. A test asserts that the `plan-spec` skill's `Verify` step names `ST coverage`, `missing`, and `manual`.
- **FS-008.6.3** Verifies FS-008.3.3. A test asserts that the `plan-spec` skill names `ponytail-review` and the merge base with origin's default branch.
- **FS-008.6.4** Verifies FS-008.3.4. A test asserts that the `plan-spec` skill's `Next wave` step names `ST claims`, `STALE`, `Wait`, and `Continue anyway`.
- **FS-008.6.5** Verifies FS-008.3.5. A manual check: `Ship` with an untested criterion lists it and asks again; with every criterion tested it runs `ST ship` on the feature branch and the family becomes `implemented`.
- **FS-008.6.6** Verifies FS-008.3.6. A test asserts that every prompt `plan` prints for a spec with no parent, and for a two-wave family whose parent has its own criteria (integration prompt included), contains `Verify`, `Review`, `Next wave`, `Ship`, and `plan-spec`, and contains the path of `spec_tool.py` only once.
- **FS-008.6.7** Verifies FS-008.3.7. A test asserts that the `plan-spec` skill says `Ship` replaces `Next wave` only in the last wave or after the integration work, and only with no other non-stale claim in the family.
- **FS-008.6.8** Verifies FS-008.3.1, FS-008.3.7. A manual check: after building a wave-1 child of a two-wave family, the question offers `Next wave`; after building the wave-2 child, with no other claim open, it offers `Ship`.
- **FS-008.6.9** Verifies FS-008.3.2. A manual check: `Verify` on a spec with one tested criterion, one untested criterion, and one manual check reports them as covered, missing, and manual.
- **FS-008.6.10** Verifies FS-008.3.3. A manual check: with `ponytail-review` installed, `Review` runs it on the branch and changes no file.
- **FS-008.6.11** Verifies FS-008.3.4. A manual check: with a sibling's non-stale claim still open, `Next wave` names that sibling and asks first, and `Wait` ends the turn with the resume line.

Each criterion is either a test or a manual check, never both, because `ST coverage` treats any criterion whose text says "manual check" as manual.

## 7. Decomposition and dependencies

None. Depends on FS-007, which writes the question style and the Plan now step this spec reuses, and edits the same `plan-spec` skill.

## 8. Open questions

None.

## 9. Deprecations

None.

## 10. Changelog

- 2026-12-12: created.
- 2026-12-12: approved.
- 2026-12-12: implemented.
