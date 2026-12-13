---
type: Capability
title: "In-chat review and plan buttons"
description: "Lets the user review a finished spec in the editor, approve it or request changes with one click, and switch straight to plan mode with the generated prompt."
tags: [feature-spec]
x-fs-id: FS-007
x-fs-status: implemented
x-fs-repo: agentic-ai-tools-plugins
x-fs-requirement: "ADR-029"
x-fs-parent: "FS-005"
x-fs-depends-on: []
x-fs-deprecates: []
x-fs-created: "2026-12-12"
---

# FS-007 In-chat review and plan buttons

Original prompt: [FS-005 prompt](prompts/FS-005.md).

## 1. Context

See FS-005 sections 1 and 2. Today `write-spec` ends with the spec file somewhere in `docs/features/`, and the user has to find it, say "approve" in their own words, ask for a plan, and copy a prompt into plan mode by hand. Claude Code has a multiple-choice question tool (AskUserQuestion) and a tool that enters plan mode (EnterPlanMode). Cursor has a multiple-choice question tool and its own Plan mode. Every plugin feature must work in both agents (`d3-forge-design:engineering/agent-plugins.md`), so each step has a fallback where a tool is missing.

## 2. Scope

### In scope

- `write-spec`: open the index and the spec when the draft is ready for review, ask Approve or Request changes, loop on changes, approve with `ST approve`, then offer the next step.
- `plan-spec`: the Plan now step, which switches to plan mode with the chosen prompt, and the same offer when the skill is started directly.

### Out of scope

- Opening the files right after `ST new`, when they still hold only the template.
- Changes to `spec_tool.py`.
- Committing or pushing the approved spec. The existing branch and pull request rules apply.

## 3. Requirements

- **FS-007.3.1** When a spec family is ready for review (FS-007.3.2), `write-spec` opens `docs/features/index.md` and the top spec of the family (the parent when it has children) in the user's editor, with the agent's open-file tool where it has one, or else, when the environment variable `TERM_PROGRAM` is `vscode`, with `cursor -r` in Cursor or `code -r` otherwise, when that command is on `PATH`. In every case it also prints both files as Markdown links relative to the repository root.
- **FS-007.3.2** Only after its consistency review step has run, section 8 of each spec in the family reads `None.`, and `ST check` exits 0, `write-spec` asks one question that names the spec IDs and their titles and offers two choices, `Approve` and `Request changes`. It asks with the agent's multiple-choice question tool where it has one, or else in text with those two words as the replies. A free-text answer (such as the tool's own "Other") is handled as `Request changes` with that text as the change.
- **FS-007.3.3** On `Request changes`, `write-spec` asks what to change unless the answer already says it, edits the specs, repeats its self-check, consistency review, and `ST check`, and then asks FS-007.3.2 again. It never sets a spec to `approved` on this path.
- **FS-007.3.4** On `Approve`, `write-spec` runs `ST approve <top ID>` and shows its output. When `approve` refuses, it shows the reasons and continues as on `Request changes`. When `approve` succeeds, it asks one question with the choices `Plan now`, `Show plan prompts`, and `Later`, in the same way as FS-007.3.2. A free-text answer is followed as an instruction.
- **FS-007.3.5** On `Plan now`, the agent runs `ST plan <top ID>`. When wave 1 holds one spec it takes that spec's prompt. When wave 1 holds two to four, it asks which to plan, with one choice per spec. When it holds more than four, the choices are the first three by ID and `Show plan prompts`. It then enters plan mode with the agent's mode-switch tool (EnterPlanMode in Claude Code) and plans with that prompt as the request. Where the agent has no such tool, it shows the prompt in one fenced block and tells the user to switch to plan mode (Shift+Tab or `/plan` in Claude Code, Plan mode in Cursor) and paste it.
- **FS-007.3.6** On `Show plan prompts`, the agent shows the output of `ST plan <top ID>` unchanged, as `plan-spec` does. On `Later`, it prints the line to resume with, `/feature-spec:plan-spec <top ID>` in Claude Code or "plan <top ID>" in any agent, and the current branch, which a later session must check out until the spec pull request merges.
- **FS-007.3.7** When `plan-spec` is started on an approved spec, after showing the output of `ST plan`, it asks the same `Plan now`, `Later` question and handles the answer as in FS-007.3.5 and FS-007.3.6.

## 4. Design

Files this work edits:

- `src/feature-spec/skills/write-spec/SKILL.md`
- `src/feature-spec/skills/plan-spec/SKILL.md`
- `src/feature-spec/plugin.yaml`
- `tests/test_feature_spec_skills.py`
- `./CHANGELOG.md`
- Generated output from `scripts/build.py`.

The steps are skill instructions, not code: the question and mode-switch tools belong to the coding agent, and a skill can only tell the agent to use them. `write-spec` gains a review step between its check and approve steps, and its approve step points to `plan-spec` for Plan now, so the plan-mode logic lives in one place.

The files open at the review gate and not after `ST new`, because after `new` they hold only the template. The editor is detected from the agent's own open-file tool first. The `code -r` and `cursor -r` fallback reuses the open window, and runs only when the session is inside that editor, so a terminal session on a server does not start an editor.

Plan now plans the chosen spec in the current session, which `plan-spec` already allows ("If the user asks you to plan one of them in this session"). The fresh-session advice stays for the other specs of a wave and for parallel sessions. The prompt is the unchanged `ST plan` output, so it carries the same claim step as a prompt pasted into a new session.

Both Claude Code's and Cursor's integrated terminals set `TERM_PROGRAM=vscode`, which is how the fallback knows the session runs inside an editor.

When `ST plan` warns that the spec files differ from `origin/main`, planning in the same session on the spec branch still works. The warning is shown, and sessions started later from `main` need the spec merged first, as `plan-spec` already says.

## 5. Security and reliability

- Opening files runs only the editor's local command on paths that the tool printed, quoted. No network call.
- Approval still goes through `ST approve`, which refuses a spec with a placeholder left or a failing check, so a click cannot approve an unfinished spec.
- Every step has a text fallback, so a missing tool never blocks the workflow.

## 6. Acceptance criteria

- **FS-007.6.1** Verifies FS-007.3.1. A test asserts that the `write-spec` skill names `docs/features/index.md`, `TERM_PROGRAM`, `code -r`, and `cursor -r`, and says to print Markdown links.
- **FS-007.6.2** Verifies FS-007.3.2. A test asserts that the `write-spec` skill names the choices `Approve` and `Request changes`, and that its review step comes after the step that runs `ST check` and before the step that runs `ST approve`.
- **FS-007.6.3** Verifies FS-007.3.3. A manual check: answering `Request changes` with "rename requirement 2" changes the spec, reruns the reviewer and the check, asks again, and leaves the spec `draft`.
- **FS-007.6.4** Verifies FS-007.3.4. A test asserts that the `write-spec` skill names `Plan now`, `Show plan prompts`, and `Later`.
- **FS-007.6.5** Verifies FS-007.3.5, FS-007.3.7. A test asserts that the `plan-spec` skill names `Plan now`, `EnterPlanMode`, Shift+Tab, and Cursor's Plan mode.
- **FS-007.6.6** Verifies FS-007.3.6. A test asserts that the `write-spec` or `plan-spec` skill names `/feature-spec:plan-spec` and says to print the current branch with it.
- **FS-007.6.7** Verifies FS-007.3.1. A manual check in VS Code with Claude Code: after review, the index and the parent spec open in editor tabs.
- **FS-007.6.8** Verifies FS-007.3.2. A manual check: the question appears only after the reviewer and the check pass.
- **FS-007.6.9** Verifies FS-007.3.4. A manual check: `Approve` on a spec with a template placeholder left shows the refusal and asks again; on a finished spec it sets `approved` and asks the next step.
- **FS-007.6.10** Verifies FS-007.3.5. A manual check in Claude Code: `Plan now` on a parent with two wave-1 children asks which child, then enters plan mode with that child's prompt. With five wave-1 children, the question offers three children and `Show plan prompts`.

Each criterion is either a test or a manual check, never both, because `ST coverage` treats any criterion whose text says "manual check" as manual.

## 7. Decomposition and dependencies

None.

## 8. Open questions

None.

## 9. Deprecations

None.

## 10. Changelog

- 2026-12-12: created.
- 2026-12-12: approved.
- 2026-12-12: implemented.
