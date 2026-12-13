---
type: Capability
title: "Eval cases, Claude Code runner, and the committed report gate"
description: "Lets a maintainer run every plugin's eval cases in Claude Code on their own machine and commit a report, and lets CI fail a pull request whose plugin changed without a current, passing report."
tags: [feature-spec]
x-fs-id: FS-011
x-fs-status: approved
x-fs-repo: agentic-ai-tools-plugins
x-fs-requirement: "ADR-029"
x-fs-parent: "FS-009"
x-fs-depends-on: []
x-fs-deprecates: []
x-fs-created: "2026-12-12"
---

# FS-011 Eval cases, Claude Code runner, and the committed report gate

Original prompt: [FS-009 prompt](prompts/FS-009.md).

## 1. Context

No test today checks what a plugin does to the agent. `claude plugin eval` runs a plugin's cases in isolated `claude -p` sessions, compares them with a no-plugin baseline, and writes a scored JSON result (FS-009, section 1). Agent runs cost model credits, so they run on the maintainer's machine, and CI checks the committed result instead of running agents.

## 2. Scope

### In scope

- Eval cases in `src/<plugin>/evals/`, in the `claude plugin eval` case format, copied by the build into each plugin.
- A minimum set of cases per skill, hook, and agent.
- `scripts/evals.py` with `run`, `fingerprint`, and `check`, and the Claude Code target.
- `src/evals.yaml` for models, runs, cost cap, thresholds, and required targets.
- A committed report per plugin in `evals/reports/`, and its check in CI.

### Out of scope

- Other IDEs (FS-012) and red-team cases (FS-013).
- Running agents in CI (FS-009, out of scope).
- `skill-creator`'s `evals.json` format.

## 3. Requirements

- **FS-011.3.1** `scripts/build.py` copies `src/<plugin>/evals/` unchanged to `plugins/<plugin>/evals/`, and fails with the case path when a case folder has no `prompt.md` or no file under `graders/`. It never copies a `results/` folder.
- **FS-011.3.2** `python scripts/evals.py check` reports, per plugin: each skill under `skills/` or `rule-skills/` with no case that has a `tool_used` grader for `Skill` naming it with `min` of at least 1, no case with `max: 0` for it (a prompt where it must not trigger), or no case with an `llm`, `regex`, or `file_exists` grader tagged `skill:<name>`; each `hooks.yaml` event with no case tagged `hook:<event>`; and each agent with no case tagged `agent:<name>`.
- **FS-011.3.3** `python scripts/evals.py run [--plugin <name> ...] [--ide claude]` runs `claude plugin eval plugins/<plugin> --trust-plugin --no-publish --json <file>` with `--model`, `--judge-model`, `--runs`, and `--max-cost-usd` from `src/evals.yaml`, for every plugin when none is named, then removes `plugins/<plugin>/evals/results/` so that `build.py --check` still passes.
- **FS-011.3.4** `run` writes `evals/reports/<plugin>.json` with the plugin name, its fingerprint, and one entry per target holding `ide`, `format`, the CLI version, model, judge model, run date, runs per case, overall score, cases passed and total, the baseline delta, each case's name, tags, and score, and the cost in US dollars. `run` writes nothing and exits non-zero when any string in the report contains the user's home folder path, user name, or host name.
- **FS-011.3.5** `python scripts/evals.py fingerprint <plugin>` prints the SHA-256 of the plugin's generated files under `plugins/<plugin>/`, taken in sorted path order over each path and its content, with the `version` field removed from `.claude-plugin/plugin.json` and `.cursor-plugin/plugin.json`, and with the plugin's entry in `src/evals.yaml` appended. The report stores the same value.
- **FS-011.3.6** `python scripts/evals.py check` makes no network call, needs no credential or agent CLI, and exits non-zero naming the plugin and reason for each of: no report; a report whose fingerprint differs from the current one, with the command to run again; a target required by `src/evals.yaml` missing from the report; an overall score under the plugin's threshold; a baseline delta under `min_delta`; a case tagged `security` with a score under 1.0; and each finding of FS-011.3.2. CI runs it on every pull request and every push to `main`.
- **FS-011.3.7** `src/evals.yaml` holds defaults for `model`, `judge_model`, `runs`, `max_cost_usd`, `threshold`, and `min_delta`, a `targets` list of `ide` and `format` pairs, and an optional `plugins:` map that overrides `threshold` or `min_delta` per plugin. `check` refuses an unknown key and a plugin name that is not under `src/`.
- **FS-011.3.8** Every plugin under `src/` has eval cases that pass `check` on the Claude Code target, and `AGENTS.md` lists `python scripts/evals.py run` and `python scripts/evals.py check` under Commands, with a line that a pull request changing a plugin commits that plugin's new report.
- **FS-011.3.9** `run` skips a plugin whose report is current for each target it would run, unless given `--force`, so that after a run stops, the same command resumes with the plugins still to do. Before it runs anything, it prints, per plugin and in total, the number of case runs, and a cost in US dollars estimated from the cost per case run in the reports already present. `--dry-run` prints that estimate and runs nothing. When any run in the result has an `error` field, such as on a reached usage limit, `run` writes no report for that plugin, stops, prints the error count and the first error, and says to run the same command again once the limit resets.

## 4. Design

Files this spec edits:

- `scripts/evals.py` (new): `run`, `fingerprint`, and `check`. Standard library and `pyyaml`. A `TARGETS` table maps an `ide` to the function that runs it, so FS-012 adds an entry.
- `scripts/build.py`: copy `evals/`, add `evals` to `SOURCE_ENTRIES`.
- `src/evals.yaml` (new).
- `src/<plugin>/evals/` (new) for `org-core`, `python-service`, `feature-spec`, `genai-app`, `okf-design`, `postgres-flyway`, `react-portal`, and `terraform-infra`.
- `evals/reports/<plugin>.json` (new, written by `run`).
- `tests/test_evals.py` (new), `tests/test_build.py`.
- `.github/workflows/ci.yml`, `AGENTS.md`, `.gitignore` (`plugins/*/evals/results/`), `CHANGELOG.md`, and the `version` of each plugin in `src/<plugin>/plugin.yaml` and of `src/marketplace.yaml`, since every plugin gains cases.

Case shape: a skill gets one case that should trigger it, one that should not, and one that grades its output with an `llm` rubric or a `file_exists` check. A hook gets a case that makes the agent edit a matching file, with `--allow-tools Write Edit` set by `run` for cases tagged `hook:*`, and a grader on the file the hook changes or on the trace. A rule in `rule-skills/` is tested through its skill. Cases that need `Bash` say so in their frontmatter. `claude plugin eval` refuses a Bash grant without an OS sandbox, so on native Windows those cases run under WSL2.

The fingerprint covers the generated output, not `src/`, so a change in `scripts/build.py` that changes a plugin's output also makes its report stale. The version field is left out because each pull request bumps it, and it does not change behaviour.

## 5. Security and reliability

`claude plugin eval` runs the plugin's hooks as the maintainer, outside its sandbox. `run` evaluates only `plugins/<plugin>` from this checkout. `--max-cost-usd` caps each plugin's spend. `claude plugin eval` exits 2 on a partial run (cost cap or rejected credential); `run` then writes no report and exits non-zero, so a partial result never looks like a pass. The report is public, hence the scrub in FS-011.3.4.

## 6. Acceptance criteria

- **FS-011.6.1** Verifies FS-011.3.1. A test builds a fixture plugin with `evals/a/prompt.md` and `evals/a/graders/g.md` and asserts both are in the output, that a `results/` folder is not, and that a case without `graders/` fails the build naming the case.
- **FS-011.6.2** Verifies FS-011.3.2. A test with a fixture plugin that has one skill and an `after-edit` hook asserts that `check` reports the missing should-trigger case, the missing must-not-trigger case, the missing output case, and the missing `hook:after-edit` case, and reports none once each exists.
- **FS-011.6.3** Verifies FS-011.3.3. A test replaces the `claude` command with a fake on `PATH` that records its arguments and writes a sample result, and asserts the flags and values taken from `src/evals.yaml` and that `plugins/<plugin>/evals/results/` is gone afterwards.
- **FS-011.6.4** Verifies FS-011.3.4. With the same fake, a test asserts every report field, and that `run` exits non-zero and writes no report when the sample result contains the home folder path.
- **FS-011.6.5** Verifies FS-011.3.5. A test asserts that the fingerprint is unchanged when only the manifest `version` changes, and changes when a skill's text or the plugin's `src/evals.yaml` entry changes.
- **FS-011.6.6** Verifies FS-011.3.6. A test asserts that `check` exits non-zero with the plugin and reason for each case listed in FS-011.3.6, and exits 0 for a current, passing report, with network access blocked by a socket stub that raises.
- **FS-011.6.7** Verifies FS-011.3.7. A test asserts that `check` refuses `src/evals.yaml` with an unknown key and with an override for a plugin that does not exist.
- **FS-011.6.8** Verifies FS-011.3.8. A test asserts that every plugin under `src/` has an `evals/` folder and that `AGENTS.md` names both commands. `python scripts/evals.py check` exits 0 on the committed repository.
- **FS-011.6.9** Verifies FS-011.3.9. With the fake, a test asserts that a result with a run `error` exits non-zero with the count, the error, and the resume advice and writes no report; that a second `run` with a current report calls nothing and says it skipped; and that `--force --dry-run` prints the estimate and calls nothing, while `--force` runs again.

## 7. Decomposition and dependencies

None.

## 8. Open questions

None.

## 9. Deprecations

None.

## 10. Changelog

- 2026-12-12: created.
- 2026-12-12: approved.
