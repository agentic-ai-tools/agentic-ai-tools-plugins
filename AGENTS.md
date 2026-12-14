# agentic-ai-tools-plugins

The `agentic-ai-tools` plugin marketplace for Claude Code and Cursor. Plugins are written once in `src/<plugin>/` and `scripts/build.py` generates `plugins/` and both marketplace files. Design: ADR-029 and `engineering/agent-plugins.md` in the private `d3-forge-design` bundle.

## Commands

```bash
python -m pip install -e ".[dev]"
python scripts/build.py          # regenerate; commit the result with the source change
python scripts/build.py --check  # what CI runs
python scripts/check_version.py  # versions are the next ones after origin/main
python scripts/check_security.py # hook allowlist, no network or secrets, no hidden text in src/
python -m pytest
python -m ruff format . && python -m ruff check .
python scripts/evals.py run [--plugin NAME] [-j 4]  # agent evals on your own Claude login
python scripts/evals.py check    # what CI runs: cases exist, reports current and passing
```

A pull request that changes a plugin commits that plugin's new `evals/reports/<plugin>.json`, from `python scripts/evals.py run --plugin <plugin>`. Hook cases run the hook's own tool, so `ruff`, `terraform`, and `oxlint` (through `npx --no-install`) must be on `PATH`.

## Repository rules

- Edit only `src/`, `scripts/`, and `tests/`. Never edit `plugins/`, `.claude-plugin/`, or `.cursor-plugin/` by hand.
- Bump once per pull request into `main`, to the next version after `main`'s: each changed plugin's `version`, and `src/marketplace.yaml`, with a `CHANGELOG.md` section for the new marketplace version naming each bump. A branch stacked on an unmerged branch does not bump again. `python scripts/check_version.py` checks this, and CI fails without it.
- A hook runs only local tools already in the target repository's toolchain. It makes no network call and reads no secret. `mcp.yaml` carries no credentials.
- This repository is public. Never commit anything that must stay private: secrets, account IDs, internal hostnames, customer names, or links into private repositories that a reader needs in order to follow a rule. A rule states the convention itself and does not rely on a private document.

## Plugins

`org-core`, `python-service`, `feature-spec`.
