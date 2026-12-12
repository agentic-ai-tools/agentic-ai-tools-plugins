---
type: Capability
title: "feature-spec user guide"
description: "Lets a new user learn the feature-spec workflow for one repository or several, and lay out a workspace that agents work well in, from a guide that ships with the plugin."
tags: [feature-spec]
x-fs-id: FS-006
x-fs-status: implemented
x-fs-repo: agentic-ai-tools-plugins
x-fs-requirement: "ADR-029"
x-fs-parent: "FS-005"
x-fs-depends-on: [FS-007, FS-008]
x-fs-deprecates: []
x-fs-created: "2026-12-12"
---

# FS-006 feature-spec user guide

Original prompt: [FS-005 prompt](prompts/FS-005.md).

## 1. Context

See FS-005 sections 1 and 2. The design keeps each repository checked out beside the others (`d3-forge-design:engineering/repository-map.md`), and `spec_tool.py design` finds the design repository as a sibling named `<prefix>-design` and contracts as `<prefix>-contracts`, or by names written as code in `AGENTS.md`. Plan prompts refer to other repositories as `../<repo>`. Consumers depend on released contract versions, not on another repository's source (`d3-forge-design:platform/repositories.md`). None of this is written down for a user. This repository is public, so nothing private may go in the guide (`d3-forge-design:engineering/agent-plugins.md`).

## 2. Scope

### In scope

- `src/feature-spec/README.md`, the guide, and a build change that ships a plugin's `README.md` with the plugin.
- A link to the guide from the root `README.md`.

### Out of scope

- Guides for other plugins.
- Behaviour of specs that are not implemented when this ships, such as FS-002 and FS-003. The guide is updated by the spec that builds them.

## 3. Requirements

- **FS-006.3.1** When `src/<plugin>/README.md` exists, `scripts/build.py` writes it unchanged to `plugins/<plugin>/README.md`. A plugin without one builds as before.
- **FS-006.3.2** `src/feature-spec/README.md` has these second-level headings, in this order: `Install`, `How it works`, `Single-repository flow`, `Multi-repository flow`, `Workspace layout`, `Commands`, `Troubleshooting`.
- **FS-006.3.3** The `Single-repository flow` section has a numbered list of steps from a prompt to a shipped spec, each saying whether the agent or the user acts: write with `write-spec`, answer questions, review in the editor, `Approve` or `Request changes`, `Plan now`, claim, build test-first, `Verify`, `Review`, `Next wave`, `Ship`. It has a Mermaid `flowchart` of the same steps, with the Request changes loop and the loop from `Next wave` back to `Plan now`.
- **FS-006.3.4** The `Multi-repository flow` section has a numbered list and a Mermaid `flowchart` showing that: the design repository holds the requirements and decisions a spec cites in section 1 and `x-fs-requirement`; a change to a shared contract is specced, built, and released in the contracts repository first; each implementing repository gets its own spec, which pins that release in `x-fs-depends-on` as `<repo>@<version>`; `write-spec` stops when one prompt would edit more than one repository (FS-001.3.10); and `plan` lists the release as an external prerequisite to check before wave 1.
- **FS-006.3.5** The `Workspace layout` section shows a folder tree with every repository as a sibling under one parent folder, the design and contracts repositories named `<prefix>-design` and `<prefix>-contracts`. It says that `design` finds them by those names or by names written as code in `AGENTS.md`, and that `docs/features/spec-tool.json` records a design folder elsewhere, or `none`. It says to put a worktree for a parallel session in the same parent folder, named the repository's name followed by `-` and a suffix (for example `acme-api-fs-012`), so that `../<repo>` and the sibling search still work, and that from a worktree `design` prints no role lines. It says to start each session at the root of the repository being changed, and to give the agent read access to the siblings (`--add-dir` or `permissions.additionalDirectories` in Claude Code, a multi-root workspace in Cursor).
- **FS-006.3.6** The `Commands` section lists every subcommand that `spec_tool.py --help` prints, each with one line, and names no other subcommand.
- **FS-006.3.7** The `Troubleshooting` section says what to do for each of these: `new` fails offline or without `origin`; `design` prints `design: none`; `plan` warns that the spec files differ from `origin/main`; `claim` refuses a spec that is not approved (FS-001.3.3); `ship` refuses while `coverage` reports a missing criterion (FS-004.3.11); the edit hook does not run because no `python` is on `PATH`.
- **FS-006.3.8** Every example repository in the guide has an `acme-` name, and every link in the guide is relative or points to this repository, Claude Code documentation, or Cursor documentation.
- **FS-006.3.9** The `feature-spec` row of the root `README.md` links to the guide.

## 4. Design

Files this work edits:

- `scripts/build.py`
- `src/feature-spec/README.md`
- `./README.md`
- `src/feature-spec/plugin.yaml`
- `tests/test_build.py`
- `tests/test_feature_spec_guide.py`
- `./CHANGELOG.md`
- Generated output from `scripts/build.py`.

**Build.** `README.md` joins `SOURCE_ENTRIES` in `scripts/build.py` and is copied as text, like a script. `plugins/<plugin>/` serves both agents and both ignore a README at run time, so one copy is the mapping for Claude Code and for Cursor. On GitHub it renders, Mermaid included, in `plugins/feature-spec/`.

**Guide.** Written for a person, not an agent. The flows describe what the user sees and decides, and name the command the agent runs at each step so a user can run it by hand. The diagrams are Mermaid, because GitHub renders it and both editors preview it.

**Commands list.** The test reads the subcommands from `spec_tool.py --help`, so when FS-003 adds `archive` the test fails until the guide lists it. That keeps the guide current without an item in FS-003.

**Worktree names.** `design` searches the parent folder for `<prefix>-design`, where the prefixes are the dash-separated leading parts of the folder's own name, so `acme-api-fs-012` still finds `acme-design`. It finds role lines by the folder name, so a worktree gets none. Fixing that is a `spec_tool.py` change, out of scope here, so the guide states it. A worktree inside the repository, such as `.claude/worktrees/`, breaks `../<repo>` in plan prompts, which is why the guide places it beside the repository.

## 5. Security and reliability

- The guide is public. It uses only `acme-` placeholder names, and links only to public pages, so it carries no private repository, host, or person.
- The build copies one more text file. No hook, network call, or secret changes.

## 6. Acceptance criteria

- **FS-006.6.1** Verifies FS-006.3.1. A test builds a fixture plugin with a `README.md` and asserts that `plugins/<plugin>/README.md` has the same text, and that a plugin without one builds with no `README.md`.
- **FS-006.6.2** Verifies FS-006.3.2. A test asserts the guide's second-level headings and their order.
- **FS-006.6.3** Verifies FS-006.3.3, FS-006.3.4. A test asserts that each of the two flow sections holds a numbered list and a ```` ```mermaid ```` block that starts with `flowchart`, that the single-repository section names `Approve`, `Request changes`, `Plan now`, `Verify`, `Review`, `Next wave`, and `Ship`, and that the multi-repository section names `x-fs-depends-on` and `<repo>@<version>`.
- **FS-006.6.4** Verifies FS-006.3.5. A test asserts that the `Workspace layout` section names `-design`, `-contracts`, `AGENTS.md`, `spec-tool.json`, `--add-dir`, `additionalDirectories`, and `acme-api-fs-012`. FS-005.6.2 checks that the layout works with the tool.
- **FS-006.6.5** Verifies FS-006.3.6. A test runs `spec_tool.py --help`, reads the subcommands from its `{new,design,...}` list, and asserts that the `Commands` section names each one and no other `spec_tool.py` subcommand.
- **FS-006.6.6** Verifies FS-006.3.7. A test asserts that the `Troubleshooting` section names `origin`, `design: none`, `origin/main`, `approved`, `coverage`, and `PATH`.
- **FS-006.6.7** Verifies FS-006.3.8. A test asserts that every Markdown link in the guide is relative or starts with `https://github.com/agentic-ai-tools/agentic-ai-tools-plugins`, `https://docs.claude.com/`, `https://code.claude.com/`, or `https://cursor.com/`, and that in the first fenced block of the `Workspace layout` section, every line at the first level below the parent folder (starting with `├── ` or `└── `) names a folder that starts with `acme-`.
- **FS-006.6.8** Verifies FS-006.3.9. A test asserts that the root `README.md` links to `plugins/feature-spec/README.md`.

## 7. Decomposition and dependencies

None. Depends on FS-007 and FS-008, so that the guide describes the in-chat buttons as built.

## 8. Open questions

None.

## 9. Deprecations

None.

## 10. Changelog

- 2026-12-12: created.
- 2026-12-12: approved.
- 2026-12-12: implemented.
