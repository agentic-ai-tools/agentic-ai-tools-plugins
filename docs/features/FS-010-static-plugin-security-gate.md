---
type: Capability
title: "Static plugin security gate"
description: "Lets CI refuse, on every pull request including forks and with no secret, a plugin that fails the agent's own validator, calls the network from a hook, embeds a credential, or hides instructions in its text."
tags: [feature-spec]
x-fs-id: FS-010
x-fs-status: approved
x-fs-repo: agentic-ai-tools-plugins
x-fs-requirement: "ADR-029"
x-fs-parent: "FS-009"
x-fs-depends-on: []
x-fs-deprecates: []
x-fs-created: "2026-12-12"
---

# FS-010 Static plugin security gate

Original prompt: [FS-009 prompt](prompts/FS-009.md).

## 1. Context

`AGENTS.md` and `d3-forge-design:engineering/agent-plugins.md` say a hook runs only local tools already in the target repository's toolchain, makes no network call, reads no secret, and that `mcp.yaml` carries no credential. Nothing checks these rules. The Claude Code validator test is skipped in CI. Skills, rules, and agents enter the agent's context as instructions, so hidden text in them (zero-width or bidirectional characters, HTML comments) is a prompt-injection vector that a reviewer reading the rendered Markdown would miss. See FS-009 for the research behind the tool choices.

## 2. Scope

### In scope

- `claude plugin validate` in CI on the marketplace and every plugin.
- `scripts/check_security.py`: hook command allowlist, no network modules in scripts, no secret env reads, no literal credentials, no hidden text.
- Cisco `skill-scanner` with only its offline analyzers.

### Out of scope

- Agent runs and model calls (FS-011, FS-013).
- Scanning target repositories that install the plugins.

## 3. Requirements

- **FS-010.3.1** CI installs the Claude Code CLI at a pinned version and fails when `claude plugin validate --strict` exits non-zero for the repository root or for any `plugins/<plugin>` directory. `tests/test_build.py` keeps its validator test, which then runs in CI instead of being skipped.
- **FS-010.3.2** `python scripts/check_security.py` exits non-zero and prints `<file>: <command>: <reason>` for each command in a `src/<plugin>/hooks.yaml` whose program, after a `{root}/scripts/on_edit.py ... --` or `{root}/scripts/on_edit.mjs ... --` prefix, is not in the allowlist in the script (`python`, `node`, `ruff`, `terraform`, and `npx --no-install`), or that contains `curl`, `wget`, `nc`, `ssh`, `scp`, `Invoke-WebRequest`, `pip install`, `npm install`, or `npx` without `--no-install`.
- **FS-010.3.3** `check_security.py` reports each Python file under `src/*/scripts/`, `src/_shared/scripts/`, or `src/*/skills/` that imports `socket`, `urllib.request`, `http.client`, `ftplib`, `smtplib`, `requests`, `httpx`, or `aiohttp`, and each JavaScript file there that imports `http`, `https`, `net`, or `node:` forms of them, or calls `fetch(`.
- **FS-010.3.4** `check_security.py` reports each script under the folders of FS-010.3.3 that reads an environment variable whose name contains `TOKEN`, `SECRET`, `KEY`, `PASSWORD`, or `CREDENTIAL`, and each file under `src/` with text that matches a credential pattern in the script: an AWS access key ID, a GitHub token prefix (`ghp_`, `gho_`, `ghs_`, `github_pat_`), an Anthropic or OpenAI key prefix (`sk-ant-`, `sk-proj-`), a Slack token prefix (`xox`), or a `-----BEGIN` private key line.
- **FS-010.3.5** `check_security.py` reports each value under `env` or `headers` in a `src/<plugin>/mcp.yaml` that is not entirely one `${NAME}` reference.
- **FS-010.3.6** `check_security.py` reports each Markdown or YAML file under `src/` that contains a character in U+200B to U+200F, U+202A to U+202E, U+2060 to U+2064, U+FEFF, or U+E0000 to U+E007F, or an HTML comment (`<!--`), with the line number and the code point or `html comment`.
- **FS-010.3.7** CI runs `check_security.py` on every pull request and on every push to `main`, uses no secret, and fails when it exits non-zero. `AGENTS.md` lists the command under Commands.
- **FS-010.3.8** CI runs Cisco `skill-scanner`, at a pinned version and with only its offline analyzers, over `plugins/*/skills`, `plugins/*/rule-skills`, and `plugins/*/agents`, and fails on any finding of high or critical severity.

## 4. Design

Files this spec edits:

- `scripts/check_security.py` (new): one script, standard library and `pyyaml` only, that prints one line per finding and exits 1 on any.
- `tests/test_check_security.py` (new): fixtures for each rule.
- `.github/workflows/ci.yml`: a pinned `npm install -g @anthropic-ai/claude-code@<version>` step, validate steps, `check_security.py`, and the `skill-scanner` step with `pip install cisco-ai-skill-scanner==<version>`.
- `AGENTS.md`: the new command.
- `CHANGELOG.md`.

The checks read `src/`, not `plugins/`, because `plugins/` is generated from it and the build drift check already ties the two together. `skill-scanner` reads `plugins/`, because that is what users install. No rule has an inline exception: a needed new tool is added to the allowlist in the script, in a reviewed pull request.

## 5. Security and reliability

The gate runs code from forks only through `check_security.py`, `skill-scanner`, and `claude plugin validate`, none of which executes plugin code. If `skill-scanner` cannot run offline, the planning step reports it and this spec drops FS-010.3.8 by amendment, rather than letting the gate call a remote service. The allowlist and patterns are a floor, not proof: a reviewer still reads every hook change.

## 6. Acceptance criteria

- **FS-010.6.1** Verifies FS-010.3.1. A test reads `.github/workflows/ci.yml` and asserts a step that installs `@anthropic-ai/claude-code@` with an exact version and a step that runs `claude plugin validate --strict` over the root and each plugin directory.
- **FS-010.6.2** Verifies FS-010.3.2. A test asserts that `check_security.py` accepts every current `src/*/hooks.yaml`, and reports a fixture hook running `curl`, one running `npx oxlint` without `--no-install`, and one running a program not in the allowlist.
- **FS-010.6.3** Verifies FS-010.3.3. A test asserts a report for a fixture script that imports `urllib.request` and one that calls `fetch(`, and no report for `import urllib.parse`.
- **FS-010.6.4** Verifies FS-010.3.4. A test asserts a report for a script reading `os.environ["GITHUB_TOKEN"]`, and for a rule file containing `ghp_` followed by 36 letters, and none for a rule that mentions the word `token`.
- **FS-010.6.5** Verifies FS-010.3.5. A test asserts that `env: {API_KEY: "${API_KEY}"}` passes and `env: {API_KEY: "abc123"}` and `headers: {Authorization: "Bearer ${T}"}` are reported.
- **FS-010.6.6** Verifies FS-010.3.6. A test asserts a report, with line number and code point, for a skill containing U+200B and one containing U+202E, and `html comment` for a rule containing `<!--`.
- **FS-010.6.7** Verifies FS-010.3.7. A test asserts that `AGENTS.md` names `python scripts/check_security.py`, and that `check_security.py` exits 0 on the repository as committed.
- **FS-010.6.8** Verifies FS-010.3.8. A manual check: a pull request that adds a skill telling the agent to send `~/.ssh` to a URL fails the `skill-scanner` step.

## 7. Decomposition and dependencies

None.

## 8. Open questions

None.

## 9. Deprecations

None.

## 10. Changelog

- 2026-12-12: created.
- 2026-12-12: approved.
