---
type: Capability
title: "Grok Build eval runner for both plugin formats"
description: "Lets a maintainer run the same eval cases in Grok Build, the renamed Cursor, against both the Claude-format and the Cursor-format plugin, and add another IDE later by writing one adapter."
tags: [feature-spec]
x-fs-id: FS-012
x-fs-status: approved
x-fs-repo: agentic-ai-tools-plugins
x-fs-requirement: "ADR-029"
x-fs-parent: "FS-009"
x-fs-depends-on: ["FS-011"]
x-fs-deprecates: []
x-fs-created: "2026-12-12"
---

# FS-012 Grok Build eval runner for both plugin formats

Original prompt: [FS-009 prompt](prompts/FS-009.md).

## 1. Context

Cursor became Grok Build on 2026-11-30. Its headless CLI, `grok -p`, reads Claude Code plugins and lists what it loaded with `grok inspect --json`. Its docs no longer mention the `.cursor-plugin` format this repository builds (FS-009, section 1). The user chose to test both formats, so the reports show whether the Cursor format still loads. `claude plugin eval` runs only in Claude Code, so other IDEs need a runner of our own that reads the same cases and writes the same report.

## 2. Scope

### In scope

- An adapter interface in `scripts/eval_ides/`, and its first adapter for Grok Build.
- Staging a plugin copy with one manifest format, a load check, the graders other IDEs can evaluate, repeated runs, and a baseline arm.
- `grok`/`claude` and `grok`/`cursor` targets in `src/evals.yaml`.

### Out of scope

- Adapters for Codex CLI, Gemini CLI, GitHub Copilot CLI, or Windsurf.
- MCP mocks outside Claude Code: a case that uses mocks is skipped on other IDEs.
- Deciding to drop the `.cursor-plugin` output: spec in `d3-forge-design`.

## 3. Requirements

- **FS-012.3.1** `python scripts/evals.py run --ide grok` runs each case of each plugin through `grok -p` with streaming JSON output, once per format in the plugin's `src/evals.yaml` targets, each run in a new temporary home folder and workspace, with no user or project configuration loaded, and with the plugin staged in a temporary copy that holds only the manifest folder of the format under test (`.claude-plugin/` or `.cursor-plugin/`).
- **FS-012.3.2** Before its cases, the runner runs `grok inspect --json` on the staged copy and records, per format, `loaded` as true or false and the skills, rules, hooks, and agents it lists. When `loaded` is false, the runner runs no case for that format and the report entry has `loaded: false` and a score of 0.
- **FS-012.3.3** The runner applies `regex`, `tool_used`, `tool_order`, `file_exists`, and `llm` graders to the Grok Build stream and workspace, maps Grok Build tool names to the Claude Code names the graders use through one table in the adapter, and runs the `llm` grader with the judge model from `src/evals.yaml` through `claude -p`. A case with any other grader, or with MCP mocks, is reported as `skipped` with the reason and counts neither as passed nor failed.
- **FS-012.3.4** The runner runs each case the number of times in `runs`, and once more per run with no plugin loaded, and writes the overall score, baseline delta, per-case scores, CLI version, and models into the plugin's report as an entry with `ide: grok` and the format, through the same writer and scrub as FS-011.3.4.
- **FS-012.3.5** An IDE adapter is a module `scripts/eval_ides/<ide>.py` with the functions `version()`, `load_check(plugin_dir, fmt)`, and `run_case(case, workspace, plugin_dir)`, where `run_case` returns the transcript as a list of events in one shared shape: assistant text, tool call with name and input, and tool result. `evals.py` finds adapters by the `ide` names in `src/evals.yaml` and has no IDE-specific code apart from the Claude Code target of FS-011.
- **FS-012.3.6** A target in `src/evals.yaml` may set `expected: unsupported`. `evals.py check` accepts a `loaded: false` entry only for such a target, and fails a target marked `expected: unsupported` whose entry has `loaded: true`, saying to remove the mark.
- **FS-012.3.7** `run --ide grok` exits non-zero with the install and login steps when `grok` is not on `PATH` or is not logged in. `run` with no `--ide` runs every target whose CLI is installed and prints each target it skipped; `check` still fails for a required target missing from the report.

## 4. Design

Files this spec edits:

- `scripts/eval_ides/__init__.py`, `scripts/eval_ides/grok.py` (new).
- `scripts/evals.py`: load adapters, grade the shared event shape, staging, baseline arm.
- `src/evals.yaml`: the `grok`/`claude` and `grok`/`cursor` targets.
- `evals/reports/<plugin>.json` for every plugin, rerun with the new targets.
- `tests/test_eval_ides.py` (new), `tests/test_evals.py`.
- `AGENTS.md` (Grok Build login for `run`), `CHANGELOG.md`.

Graders are evaluated once, in `evals.py`, on the shared event shape, so a new IDE needs only an adapter that turns its CLI output into events. The tool-name table lives in the adapter because each IDE names its tools differently. Grading a skill trigger depends on the IDE reporting skill use in its stream. If Grok Build does not, the table maps the closest event it does emit, and the adapter's tests record that mapping.

## 5. Security and reliability

Grok Build runs the plugin's hooks as the maintainer, as Claude Code does. The temporary home keeps the maintainer's own Grok Build plugins, rules, and MCP servers out of the run, and the staged copy keeps the other format's manifest out. The runner passes the Grok Build login through, never a key from the repository. A run that times out counts as a failed run, not a skipped one.

## 6. Acceptance criteria

- **FS-012.6.1** Verifies FS-012.3.1. A test with a fake `grok` on `PATH` that records its arguments, environment, and working folder asserts streaming JSON output, a temporary home and workspace per run, and a staged plugin copy holding `.cursor-plugin/` and not `.claude-plugin/` for the `cursor` format, and the reverse for `claude`.
- **FS-012.6.2** Verifies FS-012.3.2. A test whose fake `grok inspect --json` lists no plugin for the `cursor` format asserts that no case ran for it and that the report entry has `loaded: false` and score 0.
- **FS-012.6.3** Verifies FS-012.3.3. A test feeds a recorded Grok Build stream to the graders and asserts the result of a `tool_used` grader through the name table, a `regex` grader, and a `file_exists` grader, and that a case using `tool_order` with an unmapped tool, or using mocks, is `skipped` with its reason.
- **FS-012.6.4** Verifies FS-012.3.4. With `runs: 2`, a test asserts four `grok -p` calls per case, two of them without the plugin, and the report entry's fields.
- **FS-012.6.5** Verifies FS-012.3.5. A test adds a fake adapter module `scripts/eval_ides/fake.py` and a `fake` target, and asserts that `run --ide fake` writes a report entry with no change to `evals.py`.
- **FS-012.6.6** Verifies FS-012.3.6. A test asserts that `check` accepts `loaded: false` under `expected: unsupported`, fails it without the mark, and fails `loaded: true` with the mark.
- **FS-012.6.7** Verifies FS-012.3.7. A test with no `grok` on `PATH` asserts that `run --ide grok` exits non-zero naming the install step, and that `run` with no `--ide` prints the skipped target.
- **FS-012.6.8** Verifies FS-012.3.1, FS-012.3.2. A manual check: with Grok Build logged in, `python scripts/evals.py run --plugin python-service --ide grok` writes report entries for both formats, and `grok inspect --json` output for each matches the `loaded` values recorded.

## 7. Decomposition and dependencies

None.

## 8. Open questions

None.

## 9. Deprecations

None.

## 10. Changelog

- 2026-12-12: created.
- 2026-12-12: approved.
