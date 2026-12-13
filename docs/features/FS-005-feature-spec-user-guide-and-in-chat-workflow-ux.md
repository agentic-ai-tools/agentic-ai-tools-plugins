---
type: Capability
title: "feature-spec user guide and in-chat workflow UX"
description: "Lets a new user learn the feature-spec workflow from one guide with flow diagrams and a workspace layout, and move from a written spec to plan mode by answering in-chat questions instead of typing commands."
tags: [feature-spec]
x-fs-id: FS-005
x-fs-status: implemented
x-fs-repo: agentic-ai-tools-plugins
x-fs-requirement: "ADR-029"
x-fs-parent: ""
x-fs-depends-on: []
x-fs-deprecates: []
x-fs-created: "2026-12-12"
---

# FS-005 feature-spec user guide and in-chat workflow UX

Original prompt: [FS-005 prompt](prompts/FS-005.md).

## 1. Context

The `feature-spec` plugin now has fifteen `spec_tool.py` commands, two skills, two agents, and a hook. Its only documentation is one row in the root `README.md` and the skills themselves, which are written for the agent, not for a person. A new user cannot tell from them:

- what the steps from a prompt to a shipped spec are, and which of them the agent does and which the user decides;
- how a feature that touches a design repository, a shared contracts repository, and several implementing repositories is split into one spec per repository, and in what order;
- how to lay out repositories on a machine so that `spec_tool.py design` finds the design and contracts repositories, plan prompts resolve `../<repo>`, and parallel sessions in worktrees still see their siblings.

The in-chat workflow is also hard to follow. After `write-spec` drafts a spec, the user has to find the file, read it, say "approve" in their own words, then ask for a plan, then copy a prompt into plan mode by hand.

The plugins follow `d3-forge-design:adr/ADR-029-agent-plugin-marketplace.md`. Every plugin is written once in `src/` and works in both Claude Code and Cursor (`d3-forge-design:engineering/agent-plugins.md`). This repository is public, so the guide uses placeholder names and depends on no private document.

## 2. Scope

### In scope

- A user guide for `feature-spec` that ships with the plugin, with step-by-step flows and Mermaid diagrams for a single repository and for several repositories, a workspace layout, a command list, and troubleshooting (FS-006).
- In-chat steps in the `write-spec` and `plan-spec` skills: open the index and the spec in the editor, ask Approve or Request changes, and after approval offer Plan now, which switches to plan mode with the generated prompt (FS-007).
- After each spec of a wave is built, offer Verify, Review (with an installed code-review skill such as `ponytail-review`), and Next wave, or Ship for the last wave (FS-008). Plan prompts gain one line so a fresh session offers them too.

### Out of scope

- Changes to `spec_tool.py` commands or their output, other than the one plan-prompt line of FS-008.
- A web page, an MCP server, or any UI outside the agent's chat and the editor.
- Guides for the other plugins. The build change in FS-006 lets them add one later.
- Documenting behaviour of specs that are not yet implemented, such as FS-002's draft pull request guard.

## 3. Requirements

None. The child specs FS-006, FS-007, and FS-008 hold the requirements.

## 4. Design

The guide is `src/feature-spec/README.md`, and the build copies it into the plugin. The in-chat steps are instructions in the two skills and use the question and mode-switch tools the coding agent already has, with a text fallback where it has none. The only script change is one line in plan prompts (FS-008.3.6). No hook or network call is added for the UX.

## 5. Security and reliability

No new trust boundary. Opening a file runs the editor's own local command on paths the tool printed. Approval still goes through `ST approve`, which refuses an unfinished spec. The guide carries no private names, hosts, or links.

## 6. Acceptance criteria

- **FS-005.6.1** Verifies FS-006.3.3, FS-007.3.2, FS-007.3.4, FS-007.3.5, FS-008.3.1, FS-008.3.5. A manual check of the whole path, which the children check only step by step: in a scratch repository with a bare `origin`, a user who follows the guide's single-repository steps types only the feature prompt and the answers to questions, and reaches a plan-mode session for the spec by choosing `Approve` and then `Plan now`, and after the build ships it by choosing `Verify` and then `Ship`.
- **FS-005.6.2** Verifies FS-006.3.5. A test lays out `acme-api`, `acme-design`, and `acme-contracts` side by side, plus a worktree folder `acme-api-fs-012` beside them as the guide advises, and asserts that `design` run from the worktree prints `design: ` with the `acme-design` path, a `context:` line for `acme-contracts`, `repo: acme-api-fs-012`, and `no mention of acme-api-fs-012`, as the guide states. FS-006.6.4 checks the guide's text.

## 7. Decomposition and dependencies

- Wave 1: FS-007 In-chat review and plan buttons.
- Wave 2: FS-008 Wave completion buttons, which depends on FS-007 because both edit the `plan-spec` skill and FS-008 reuses its question style.
- Wave 3: FS-006 feature-spec user guide, which depends on FS-007 and FS-008 so that the guide describes the buttons as built.

All three change `src/feature-spec/plugin.yaml` and `CHANGELOG.md`, so building them one after another also avoids a conflict.

## 8. Open questions

None.

## 9. Deprecations

None.

## 10. Changelog

- 2026-12-12: created.
- 2026-12-12: approved.
- 2026-12-12: implemented.
