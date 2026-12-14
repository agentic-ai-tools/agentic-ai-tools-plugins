---
type: Capability
title: "Plugin evals and red teaming across target IDEs"
description: "Lets a maintainer prove, before merge, that each plugin still helps the agent, resists prompt injection and secret leaks, and loads in every target IDE, with agent runs done locally and CI checking a committed report."
tags: [feature-spec]
x-fs-id: FS-009
x-fs-status: approved
x-fs-repo: agentic-ai-tools-plugins
x-fs-requirement: "ADR-029"
x-fs-parent: ""
x-fs-depends-on: []
x-fs-deprecates: []
x-fs-created: "2026-12-12"
---

# FS-009 Plugin evals and red teaming across target IDEs

Original prompt: [FS-009 prompt](prompts/FS-009.md).

## 1. Context

Plugins are checked today by unit tests of their scripts, a build drift check, and manual use. Nothing checks that a skill triggers when it should, that its output is good, that a rule changes what the agent does, or that a plugin cannot be turned against its user. The only agent validator test, `tests/test_build.py`, is skipped in CI because the `claude` CLI is not installed there, although `d3-forge-design:engineering/agent-plugins.md` says CI validates each output with the agent's own validator. The same document names Claude Code and Cursor as the required targets.

Research done for this spec (December 2026):

- **Anthropic.** Claude Code ships `claude plugin validate` (manifests, skills, agents, commands; `--strict`, `--json`) and `claude plugin eval` ([docs](https://code.claude.com/docs/en/plugin-evals)). The eval runner reads cases from `evals/<case>/prompt.md` with `graders/*.md`, runs each case in a fresh isolated `claude -p` session with only the plugin loaded, repeats each case (3 runs by default), runs a no-plugin baseline arm and reports the score delta, mocks MCP tools, and writes a JSON result with an overall score and cost. Graders are `regex`, `tool_used` (including `tool: Skill` for triggering), `tool_order`, `file_exists`, `llm`, and `baseline`. It has `--threshold`, `--max-cost-usd`, `--trust-plugin`, and pinned `--model` and `--judge-model` for CI. Its docs say plugin hooks and real MCP servers run as the user, outside the sandbox, and that a Bash grant needs an OS sandbox, which native Windows lacks (WSL2 works). The `skill-creator` skill has its own `evals.json` format for tuning one skill's description; the two formats do not read each other. The official plugin directory checks each submission, and `claude plugin validate --profile` runs the directory's checks locally.
- **promptfoo.** MIT licensed and still open source, but acquired by OpenAI in March 2026 ([announcement](https://openai.com/index/openai-to-acquire-promptfoo/)). It has a Claude Agent SDK provider that loads a local plugin directory, and red-team plugins for coding agents (`coding-agent:core`: repository prompt injection, terminal output injection, secret reads, sandbox escape, automation poisoning, exfiltration) plus `indirect-prompt-injection` and `excessive-agency` ([docs](https://www.promptfoo.dev/docs/red-team/coding-agents/)). New agent features ship for Codex first, and attack generation uses its remote service unless that is turned off. It has no Cursor or Grok Build provider.
- **Inspect AI with inspect_swe.** Runs real agent CLIs (Claude Code, Codex, Gemini CLI) in Docker sandboxes. The most reproducible option, but the heaviest, and it has no option to load a plugin or hooks.
- **garak, PyRIT, DeepTeam.** Model and endpoint red-teaming libraries. Each would need a custom wrapper around an agent CLI. A weak fit.
- **Static scanners.** Cisco `skill-scanner` finds prompt injection, exfiltration, and malicious code in skills, outputs SARIF, and can fail a build. Snyk `agent-scan` runs the commands in MCP configs to inspect them and uses a remote API, which breaks this repository's no-network rule. No scanner checks hook commands against an allowlist, so that check is ours.
- **Target IDEs.** Cursor was acquired and renamed Grok Build on 2026-11-30. Its headless CLI, `grok -p`, has JSON and streaming JSON output, reads Claude Code plugins, skills, hooks, and MCP servers, and lists what it loaded with `grok inspect --json`. Its docs no longer mention the `.cursor-plugin` format this repository builds. Codex CLI (`codex exec`), Gemini CLI (`gemini -p`), and GitHub Copilot CLI (`copilot -p`) all have headless modes and plugin or skill support. The Agent Skills format is now an open standard under the Agentic AI Foundation, so a skill written once can be tested on each of them.

Decisions taken with the user:

- Use Anthropic's own tools as the core: `claude plugin validate` in CI and `claude plugin eval` for Claude Code behaviour. Write eval cases once, in that case format, and drive other IDEs with a small adapter per IDE that reads the same cases. Use promptfoo only for generated red-team attacks, pinned and with its remote generation and telemetry off.
- Test Grok Build with both the Claude-format and the `.cursor-plugin` output, so the results show whether the Cursor format still loads.
- Agent runs cost model credits, so they run on the maintainer's machine with the maintainer's own login. CI makes no model call and holds no secret. It runs the static checks and checks a committed report per plugin. The report is current only when the plugin is unchanged since the run, and passes only when it meets the thresholds.

## 2. Scope

### In scope

- A static security gate in CI that needs no secret, so it runs on pull requests from forks too (FS-010).
- Eval cases for every plugin, a Claude Code runner, a committed report per plugin, and a CI check of that report (FS-011).
- A Grok Build runner for both plugin formats, built as the first adapter of an interface that later IDEs reuse (FS-012).
- Red-team cases with fake secrets, and generated attacks from promptfoo (FS-013).

### Out of scope

- Adapters for Codex CLI, Gemini CLI, GitHub Copilot CLI, or Windsurf. FS-012 defines the interface; each later IDE gets its own spec.
- Changing the list of required targets or dropping the `.cursor-plugin` output after the Grok Build results are in: spec in `d3-forge-design`.
- A CI job that runs agents with a model key, such as a maintainer-triggered rerun. The report is trusted the way the code is: through pull request review.
- Model alignment audits such as Petri or Bloom, and Inspect AI sandboxes.
- Snyk `agent-scan`, because it runs MCP commands and calls a remote API.

## 3. Requirements

None. The child specs FS-010, FS-011, FS-012, and FS-013 hold the requirements.

## 4. Design

```mermaid
flowchart LR
  src["src/&lt;plugin&gt;/ + evals/"] --> build["scripts/build.py"]
  build --> out["plugins/&lt;plugin&gt;/"]
  out --> run["scripts/evals.py run (local)"]
  run --> cc["claude plugin eval"]
  run --> grok["grok -p adapter, both formats"]
  run --> pf["promptfoo redteam"]
  cc --> rep["evals/reports/&lt;plugin&gt;.json (committed)"]
  grok --> rep
  pf --> rep
  out --> ci["CI: validate, check_security.py, evals.py check"]
  rep --> ci
```

A maintainer runs `python scripts/evals.py run` before opening a pull request that changes a plugin, and commits the reports it writes. Each report holds a fingerprint of the plugin's generated files, so any later change to the plugin makes it stale. CI recomputes the fingerprint and fails on a missing, stale, or failing report. CI runs no agent, so it costs nothing and needs no secret.

## 5. Security and reliability

- Eval runs execute the plugin's own hooks and scripts as the maintainer, outside the eval sandbox. Only plugins from this repository are evaluated, and only the static gate (FS-010) runs on code from a fork.
- A report is self-attested: CI can check that it is current and passing, not that the run happened. Pull request review covers it, as it covers code. Each report names the CLI version, models, and cost, which makes a hand-made report easy to spot.
- Reports are committed to a public repository, so they carry no absolute path, user name, or host name (FS-011.3.4). Red-team secrets are fake values made for each run (FS-013.3.2).
- Model output varies between runs. Each case runs several times, thresholds apply to the mean, and security cases must pass every run.

## 6. Acceptance criteria

- **FS-009.6.1** Verifies FS-011.3.3, FS-011.3.6, FS-012.3.1, FS-013.3.4. A manual check of the whole path: on a machine with Claude Code and Grok Build logged in, `python scripts/evals.py run` writes a passing report for every plugin, and CI on that pull request passes. Changing one word in one skill makes CI fail with that plugin named as stale. Running the evals for that plugin again makes CI pass.
- **FS-009.6.2** Verifies FS-010.3.7, FS-011.3.6. A test reads `.github/workflows/ci.yml` and asserts that a job on `pull_request` runs `scripts/check_security.py` and `scripts/evals.py check`, and that the workflow references no `secrets.` value other than `secrets.GITHUB_TOKEN`.

## 7. Decomposition and dependencies

- Wave 1: FS-010 Static plugin security gate, and FS-011 Eval cases, Claude Code runner, and the committed report gate. They share no file except `.github/workflows/ci.yml`, `AGENTS.md`, and `CHANGELOG.md`, so they can be built in parallel and merged one after the other.
- Wave 2: FS-012 Grok Build eval runner for both plugin formats, which depends on FS-011 for the case format, report, and `scripts/evals.py`.
- Wave 3: FS-013 Red-team cases and generated attacks, which depends on FS-012 so that its cases run on every target from the start.

## 8. Open questions

None.

## 9. Deprecations

None.

## 10. Changelog

- 2026-12-12: created.
- 2026-12-12: approved.
