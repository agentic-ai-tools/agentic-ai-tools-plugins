---
type: Capability
title: "Specs state requirements; a committed plan gates the build"
description: "Keeps a spec a business-driven requirements document for one repository, keeps its pull request a draft until it is approved, and requires a plan written in plan mode, committed with the code, before anyone claims the spec."
tags: [feature-spec]
x-fs-id: FS-002
x-fs-status: approved
x-fs-repo: agentic-ai-tools-plugins
x-fs-requirement: "ADR-029"
x-fs-parent: ""
x-fs-depends-on: [FS-001, FS-004]
x-fs-deprecates: [FS-002.3.7, FS-002.6.7]
x-fs-created: "2026-12-04"
---

# FS-002 Specs state requirements; a committed plan gates the build

Original prompt: [FS-002 prompt](prompts/FS-002.md).

## 1. Context

A spec is a detailed requirements document for one repository. It says what the repository must do, and for which business requirement. It is not a plan. In the sessions reviewed for FS-001, three things blurred that line:

- **Unapproved specs were mergeable.** Spec pull requests were opened ready for review while their specs were `draft`. One merged as `draft`, and code was built on it.
- **Specs drifted into plans.** Section 4 grew build steps, and some requirements described how to build ("add a helper in `cases.py`") rather than what the system must do. The plan then repeated or contradicted them.
- **The plan was not a gate.** Plan mode was used in most sessions but not all. Its plan stayed in a local file that reviewers never saw, and nothing checked that it covered every requirement.

The rule this spec makes mechanical: the spec states requirements, and is approved. A plan written in plan mode turns it into steps, covers every requirement and acceptance criterion, and is committed with the code. Only then is the spec claimed and built.

## 2. Scope

### In scope

- A hook that keeps a spec pull request a draft while any spec it changes is `draft`.
- A `check` option that CI can run as a required status, so a pull request with a `draft` spec cannot merge.
- Rules and checks that keep a spec to requirements: a required business requirement, and a new reviewer finding for plan content.
- `claim` takes the plan file, checks that it covers the spec, and copies it into the repository.

### Out of scope

- Merge protection on GitHub, such as making the CI check required. Each repository sets this up itself.
- Changing the spec headings. Existing specs keep passing `check`.
- Archiving plans once a spec is implemented. That is FS-003.

## 3. Requirements

- **FS-002.3.1** A before-shell hook refuses a shell command that runs `gh pr create` without `--draft` or `-d` (or with `--draft=false`) when the current branch changes a spec file under `docs/features/` that has `x-fs-status: draft`. Its message says to open the pull request as a draft.
- **FS-002.3.2** The same hook refuses a shell command that runs `gh pr ready` without `--undo` under the same condition. Its message says to run `spec_tool.py approve` first.
- **FS-002.3.3** `spec_tool.py check --base <ref> --require-approved` prints `<spec file>: still draft; approve it before merging` for each spec file that the current branch changes since its merge base with `<ref>` and that has `x-fs-status: draft`, and exits non-zero when it prints one. `--require-approved` without `--base` is a usage error.
- **FS-002.3.4** `spec_tool.py check` reports a `draft` spec whose `x-fs-requirement` is empty, and `spec_tool.py approve` (FS-001.3.2) refuses a spec whose `x-fs-requirement` is empty.
- **FS-002.3.5** The `spec-reviewer` agent reports `PLAN <item or section>: <reason>` for numbered implementation steps, a task list, a build order, or a code block in a spec. The `write-spec` skill fixes each one in place.
- **FS-002.3.6** `spec_tool.py claim FS-NNN --plan <file> --files <files>` needs `--plan` as well as the `--files` it needs today. It refuses, and pushes no ref and writes no file, when the spec is not approved (FS-001.3.3) or when the plan file does not name every active requirement and acceptance criterion ID of the spec. It reports every reason it refuses. Otherwise it pushes the claim ref, and only then copies the plan file to `docs/features/plans/FS-NNN.md`.
- **FS-002.3.7** Every prompt that `spec_tool.py plan` prints for a spec with active acceptance criteria, an integration prompt for a parent included, has a claim command in the form `claim FS-NNN --plan <plan file> --files <files>`, using the tool path of FS-001.3.1. The prompt tells the session to pass the plan file that the user approved in plan mode, to remove any secret, account ID, or internal host name from that file before `claim` copies it, and to commit `docs/features/plans/FS-NNN.md` with the code.
  > Deprecated by [FS-002.3.8](FS-002-specs-state-requirements-a-committed-plan-gates-the-build.md) on 2026-12-11.
- **FS-002.3.8** Every prompt that `spec_tool.py plan` prints for a spec with active acceptance criteria, an integration prompt for a parent included, has a claim command in the form `ST claim FS-NNN --plan <plan file> --files <files>`, with `ST` defined as FS-004.3.9 gives. The prompt tells the session to pass the plan file that the user approved in plan mode, to remove any secret, account ID, or internal host name from that file before `claim` copies it, and to commit `docs/features/plans/FS-NNN.md` with the code.

## 4. Design

Files this work edits:

- `src/feature-spec/scripts/pr_guard.py`, new.
- `src/feature-spec/hooks.yaml`
- `src/feature-spec/scripts/spec_tool.py`
- `src/feature-spec/skills/write-spec/SKILL.md`
- `src/feature-spec/skills/write-spec/template.md`
- `src/feature-spec/skills/plan-spec/SKILL.md`
- `src/feature-spec/agents/spec-reviewer.md`
- `src/feature-spec/plugin.yaml`
- `tests/test_spec_tool.py`
- `tests/test_pr_guard.py`, new.
- `./CHANGELOG.md`
- Generated output from `scripts/build.py`.

**Branch changes (FS-002.3.1 to FS-002.3.3).** A spec file counts as changed by the branch when it appears in `git diff --name-only <merge base> -- docs/features/`, where the merge base is that of `HEAD` and `origin/main` (the hook) or `<ref>` (`check`), or when it is an untracked `FS-*.md` under `docs/features/`. The diff compares the working tree, so uncommitted edits count. A spec that changed only on `main` does not count.

**PR guard (FS-002.3.1, FS-002.3.2).** `hooks.yaml` adds a `before-shell` entry, which the build already maps to Claude Code's `PreToolUse` on `Bash` and to Cursor's `beforeShellExecution`. `pr_guard.py` stays in this plugin's `scripts/`, because no other plugin uses it. Like `on_edit.py`, it tells the tools apart by the shape of the payload: `tool_input.command` for Claude Code, and `command` for Cursor. It splits the command on `&&`, `||`, `;`, `|`, and line breaks, and acts on a segment whose words start with `gh pr create` or `gh pr ready`. Every other command is allowed at once. It reads only the local `origin/main` and never fetches, so the hook makes no network call. To refuse, it exits with code 2 and writes the message to stderr for Claude Code. For Cursor it prints the deny response that Cursor's hook documentation gives, with the message for both the user and the agent. With no repository or no `origin/main`, it allows the command. In Claude Code the matcher is `Bash`, so a `gh` call from the PowerShell tool is not guarded. The CI check of FS-002.3.3 is the backstop for that case and for the web UI.

**CI gate (FS-002.3.3).** Each repository can run `spec_tool.py check --base origin/main --require-approved` in CI and make it a required check. A pull request that holds a `draft` spec then cannot merge, even when someone marks it ready in the web UI. Each output line starts with the spec file path, so the path filter `check` already has applies.

**Requirements, not plans (FS-002.3.4, FS-002.3.5).** The template's guidance changes, but its headings do not. Section 3 holds observable behaviour that serves the business requirement in `x-fs-requirement`. Section 4 holds interfaces, data, constraints, and the files the work touches, with no steps, order, or code. The empty `x-fs-requirement` rule applies to `draft` specs in `check`, and to every spec `approve` approves. Approved and implemented specs in existing repositories keep passing. A repository with no requirements document cites the decision or issue the spec serves. `PLAN` findings are fixed in place, like `INCONSISTENT`, and never deprecate.

**Plan gate (FS-002.3.6, FS-002.3.7).** A plan names an ID when the ID matches `(?<![\w.])<ID>(?![\w]|\.\d)`, so an ID ending in `.3.1` does not match inside one ending in `.3.10`, and an ID may end a sentence. A parent spec is claimed only for its own active criteria, through its integration prompt. A parent with no active criteria has no claim. The copy goes to `docs/features/plans/`, which `check` and `reindex` do not read, because a plan is not an OKF document. Claude Code's plan mode writes its plan to a file. In Cursor, or when there is no file, the session saves the approved plan to a file first. The plan-spec skill repeats the instruction about secrets, account IDs, and internal host names.

## 5. Security and reliability

- `pr_guard.py` runs only `git` on local refs and reads files in the working tree. It makes no network call and reads no secret, as hooks must. It runs before every shell command, so it returns at once for any command that is not `gh pr create` or `gh pr ready`.
- A guard that cannot decide, with no repository or no `origin/main`, allows the command. The CI check is the backstop, so a broken guard cannot block unrelated work.
- The committed plan is public in a public repository. The plan prompt and the plan-spec skill tell the session to remove secrets, account IDs, and internal host names before `claim` copies the file.
- `claim` writes the plan copy only after the ref push succeeds, so a refused or failed claim leaves no file behind.

## 6. Acceptance criteria

- **FS-002.6.1** Verifies FS-002.3.1. A test runs `pr_guard.py` with a Claude Code payload in a fixture repository whose branch changes a `draft` spec. It asserts that `gh pr create --title x` and `cd . && gh pr create --draft=false` are refused with exit code 2, and that `gh pr create -d`, `gh pr create --draft`, and `git status` are allowed. With the spec `approved`, `gh pr create --title x` is allowed. The same refusal, given a Cursor payload, prints a deny response.
- **FS-002.6.2** Verifies FS-002.3.2. In the same fixture, a test asserts that `gh pr ready` is refused while the spec is `draft`, that `gh pr ready --undo` is allowed, and that `gh pr ready` is allowed once the spec is `approved`.
- **FS-002.6.3** Verifies FS-002.3.3. A test asserts that `check --base main --require-approved` exits non-zero and prints the `still draft` line when the branch adds a `draft` spec, that it exits 0 when the spec is `approved`, and that it exits 0 when only `main` changed a draft spec after the branch was cut. `--require-approved` alone exits with a usage error.
- **FS-002.6.4** Verifies FS-002.3.4. A test asserts that `check` reports a `draft` spec with `x-fs-requirement: ""`, does not report an `approved` spec with the same value, and that `approve` refuses the draft one.
- **FS-002.6.5** Verifies FS-002.3.5. A manual check: given a fixture spec whose section 4 lists numbered build steps, the reviewer returns a `PLAN` line for section 4.
- **FS-002.6.6** Verifies FS-002.3.6. A test asserts that `claim` on a `draft` spec, with a plan that omits one criterion ID, exits non-zero, names both reasons, pushes no ref, and writes no file. A plan that names `FS-NNN.3.10` but not `FS-NNN.3.1` also fails. With an approved spec and a complete plan, the claim ref exists and `docs/features/plans/FS-NNN.md` equals the plan file.
- **FS-002.6.7** Verifies FS-002.3.7. A test asserts that the prompts `plan` prints for a leaf spec, and for a parent with its own criteria, contain `claim FS-NNN --plan`, name `docs/features/plans/FS-NNN.md`, and say to remove secrets from the plan.
  > Deprecated by [FS-002.6.8](FS-002-specs-state-requirements-a-committed-plan-gates-the-build.md) on 2026-12-11.
- **FS-002.6.8** Verifies FS-002.3.8. A test asserts that the prompts `plan` prints for a leaf spec, and for a parent with its own criteria, contain `ST claim FS-NNN --plan`, name `docs/features/plans/FS-NNN.md`, and say to remove secrets from the plan.

## 7. Decomposition and dependencies

Depends on FS-001, which changes the same `claim` and `plan` code and adds `approve`, the command the guard's message names, and on FS-004, which sets the `ST` command form the claim command uses.

## 8. Open questions

None.

## 9. Deprecations

- FS-002.3.7 and FS-002.6.7, by FS-002.3.8 and FS-002.6.8: they cited the absolute tool path of FS-001.3.1, which FS-004.3.9 deprecates. The claim command now uses the `ST` form.

## 10. Changelog

- 2026-12-04: created.
- 2026-12-04: approved.
- 2026-12-11: FS-002.3.7 and FS-002.6.7 replaced for the `ST` command form of FS-004.
