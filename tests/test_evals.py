from __future__ import annotations

import getpass
import json
import socket
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build  # noqa: E402

import evals  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

CONFIG = """\
defaults:
  model: claude-sonnet-5-5
  judge_model: claude-haiku-5-5
  runs: 2
  max_cost_usd: 5
  threshold: 0.8
  min_delta: 0
targets:
  - {ide: claude, format: claude}
plugins: {}
"""

TRIGGER = (
    '---\ntype: tool_used\ntool: Skill\ninput_match: \'"skill"\\s*:\\s*"(?:[\\w-]+:)?do-it"\'\n'
)


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def case(repo: Path, name: str, tags: list[str], graders: dict[str, str]) -> None:
    base = repo / "src/demo/evals" / name
    write(base / "prompt.md", f"---\ntags: {json.dumps(tags)}\n---\n\nDo the thing.\n")
    for grader, text in graders.items():
        write(base / "graders" / f"{grader}.md", text)


def full_cases(repo: Path) -> None:
    case(
        repo,
        "do-it-uses",
        ["skill:do-it"],
        {"triggers": TRIGGER + "---\n", "output": "---\ntype: llm\n---\n\nPASS if done.\n"},
    )
    case(repo, "do-it-not-needed", [], {"no-trigger": TRIGGER + "min: 0\nmax: 0\n---\n"})
    case(
        repo,
        "hook-after-edit",
        ["hook:after-edit"],
        {"f401": "---\ntype: regex\npattern: F401\ntarget: trace\n---\n"},
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    src = tmp_path / "src/demo"
    write(src / "plugin.yaml", "name: demo\nversion: 1.0.0\ndescription: Demo plugin.\n")
    write(src / "skills/do-it/SKILL.md", "---\nname: do-it\ndescription: Does it.\n---\n\nBody\n")
    write(src / "hooks.yaml", "after-edit:\n  - command: python {root}/scripts/x.py\n")
    write(src / "scripts/x.py", "print('x')\n")
    write(tmp_path / "src/marketplace.yaml", "version: 2.3.4\n")
    write(tmp_path / "src/evals.yaml", CONFIG)
    return tmp_path


def built(repo: Path) -> Path:
    for path, text in build.build(repo).items():
        write(repo / path, text)
    return repo


def sample_result(**overrides) -> dict:
    result = {
        "schemaVersion": 1,
        "partial": False,
        "claudeVersion": "2.1.346",
        "costUsd": 0.42,
        "aggregates": {"overallScore": 0.9, "casesPassed": 2, "casesTotal": 3, "meanDelta": 0.3},
        "cases": [
            {"name": "do-it-uses", "aggregates": {"score": 1.0, "delta": 0.5}},
            {"name": "do-it-not-needed", "aggregates": {"score": 1.0, "delta": 0.0}},
            {"name": "hook-after-edit", "aggregates": {"score": 0.7, "delta": 0.4}},
        ],
    }
    result.update(overrides)
    return result


@pytest.fixture
def fake_claude(monkeypatch):
    """Stand-in for `claude plugin eval`: records argv, writes the --json result."""
    calls: list[list[str]] = []
    state = {"result": sample_result(), "returncode": 0}

    def run(cmd, **kwargs):
        calls.append(cmd)
        out = Path(cmd[cmd.index("--json") + 1])
        out.write_text(json.dumps(state["result"]), encoding="utf-8")
        plugin = Path(cmd[3])
        write(plugin / "evals/results/2026/aggregate-result.json", "{}")  # what a run leaves
        return subprocess.CompletedProcess(cmd, state["returncode"], "", "")

    monkeypatch.setattr(evals.subprocess, "run", run)
    return calls, state


def report(repo: Path) -> dict:
    return json.loads((repo / "evals/reports/demo.json").read_text(encoding="utf-8"))


def test_coverage_names_each_missing_case(repo: Path) -> None:
    # FS-011.6.2
    built(repo)
    found = evals.coverage(repo, "demo")
    assert any("do-it" in f and "should trigger" in f for f in found)
    assert any("do-it" in f and "must not trigger" in f for f in found)
    assert any("do-it" in f and "output" in f for f in found)
    assert any("hook:after-edit" in f for f in found)
    assert len(found) == 4, found
    full_cases(repo)
    built(repo)
    assert evals.coverage(repo, "demo") == []


def test_run_passes_the_configured_flags_and_cleans_up(repo: Path, fake_claude) -> None:
    # FS-011.6.3
    calls, _ = fake_claude
    full_cases(repo)
    built(repo)
    assert evals.main(["run", "--plugin", "demo", "-j", "3"], root=repo) == 0
    cmd = calls[0]
    assert cmd[:4] == ["claude", "plugin", "eval", str(repo / "plugins/demo")]
    flag = {k: cmd[cmd.index(k) + 1] for k in ("--model", "--judge-model", "--runs")}
    assert flag == {
        "--model": "claude-sonnet-5-5",
        "--judge-model": "claude-haiku-5-5",
        "--runs": "2",
    }
    assert cmd[cmd.index("--max-cost-usd") + 1] == "5"
    assert cmd[cmd.index("--threshold") + 1] == "0"
    assert cmd[cmd.index("--concurrency") + 1] == "3"
    for f in ("--trust-plugin", "--no-publish", "--output-dir", "--report"):
        assert f in cmd
    assert cmd[cmd.index("--allow-tools") + 1 : cmd.index("--allow-tools") + 3] == ["Write", "Edit"]
    assert not (repo / "plugins/demo/evals/results").exists()


def test_run_writes_a_scrubbed_report(repo: Path, fake_claude) -> None:
    # FS-011.6.4
    _, state = fake_claude
    full_cases(repo)
    built(repo)
    assert evals.main(["run", "--plugin", "demo"], root=repo) == 0
    data = report(repo)
    assert data["plugin"] == "demo"
    assert data["fingerprint"] == evals.fingerprint(repo, "demo")
    [entry] = data["targets"]
    assert entry["ide"] == "claude" and entry["format"] == "claude"
    assert entry["cli_version"] == "2.1.346"
    assert entry["model"] == "claude-sonnet-5-5" and entry["judge_model"] == "claude-haiku-5-5"
    assert entry["runs"] == 2 and len(entry["date"]) == 10
    assert entry["overall_score"] == 0.9
    assert (entry["cases_passed"], entry["cases_total"]) == (2, 3)
    assert entry["baseline_delta"] == 0.3 and entry["cost_usd"] == 0.42
    uses = next(c for c in entry["cases"] if c["name"] == "do-it-uses")
    assert uses == {"name": "do-it-uses", "tags": ["skill:do-it"], "score": 1.0, "delta": 0.5}

    (repo / "evals/reports/demo.json").unlink()
    leaky = sample_result()
    leaky["cases"][0]["name"] = str(Path.home() / "x")
    state["result"] = leaky
    assert evals.main(["run", "--plugin", "demo"], root=repo) == 1
    assert not (repo / "evals/reports/demo.json").exists()

    for bad, code in (
        (sample_result(partial=True, partialReason="cost_ceiling"), 2),
        (sample_result(), 1),
    ):
        state["result"], state["returncode"] = bad, code
        assert evals.main(["run", "--plugin", "demo"], root=repo) == 1
        assert not (repo / "evals/reports/demo.json").exists()


def test_run_resumes_estimates_and_stops_on_api_errors(repo: Path, fake_claude, capsys) -> None:
    # FS-011.6.9
    calls, state = fake_claude
    full_cases(repo)
    built(repo)
    errored = sample_result()
    errored["cases"][0]["runs"] = [{"error": "API Error: usage limit reached"}]
    state["result"], state["returncode"] = errored, 1
    assert evals.main(["run"], root=repo) == 1
    out = capsys.readouterr().out
    assert "1 runs ended on an API error" in out and "usage limit reached" in out
    assert "run the same command again" in out
    assert not (repo / "evals/reports/demo.json").exists()

    state["result"], state["returncode"] = sample_result(), 0
    assert evals.main(["run"], root=repo) == 0
    calls.clear()
    capsys.readouterr()
    assert evals.main(["run"], root=repo) == 0
    assert calls == [] and "report is current; skipped" in capsys.readouterr().out

    cases = len(evals.cases(repo / "plugins/demo"))
    assert evals.main(["run", "--force", "--dry-run"], root=repo) == 0
    out = capsys.readouterr().out
    assert calls == [] and f"demo: {cases * 2} case runs, about $0.42" in out
    assert evals.main(["run", "--force"], root=repo) == 0 and len(calls) == 1


def test_fingerprint_ignores_version_only(repo: Path) -> None:
    # FS-011.6.5
    first = evals.fingerprint(repo, "demo")
    write(repo / "src/demo/plugin.yaml", "name: demo\nversion: 1.0.1\ndescription: Demo plugin.\n")
    assert evals.fingerprint(repo, "demo") == first
    write(
        repo / "src/demo/skills/do-it/SKILL.md",
        "---\nname: do-it\ndescription: Does it.\n---\n\nNew\n",
    )
    second = evals.fingerprint(repo, "demo")
    assert second != first
    write(
        repo / "src/evals.yaml", CONFIG.replace("plugins: {}", "plugins:\n  demo: {threshold: 0.9}")
    )
    assert evals.fingerprint(repo, "demo") != second


def passing_report(repo: Path, **entry_overrides) -> None:
    entry = {
        "ide": "claude",
        "format": "claude",
        "overall_score": 0.9,
        "baseline_delta": 0.2,
        "cases": [{"name": "do-it-uses", "tags": ["skill:do-it"], "score": 1.0, "delta": 0.2}],
    }
    entry.update(entry_overrides)
    body = {"plugin": "demo", "fingerprint": evals.fingerprint(repo, "demo"), "targets": [entry]}
    write(repo / "evals/reports/demo.json", json.dumps(body))


def test_check_names_each_reason_offline(repo: Path, monkeypatch, capsys) -> None:
    # FS-011.6.6
    def no_network(*args, **kwargs):
        raise AssertionError("check must not open a socket")

    monkeypatch.setattr(socket, "socket", no_network)
    full_cases(repo)
    built(repo)

    def problems() -> str:
        code = evals.main(["check"], root=repo)
        out = capsys.readouterr().out
        assert (code == 0) == (out == ""), out
        return out

    assert "demo: no report" in problems()
    passing_report(repo)
    assert problems() == ""
    passing_report(repo, overall_score=0.5)
    assert "demo: claude/claude score 0.5 is under the threshold 0.8" in problems()
    passing_report(repo, baseline_delta=-0.1)
    assert "demo: claude/claude baseline delta -0.1 is under 0" in problems()
    passing_report(repo, cases=[{"name": "rt", "tags": ["security"], "score": 0.67}])
    assert "demo: claude/claude security case rt scored 0.67" in problems()
    passing_report(repo, ide="grok")
    assert "demo: no report entry for target claude/claude" in problems()
    passing_report(repo)
    write(
        repo / "src/demo/skills/do-it/SKILL.md",
        "---\nname: do-it\ndescription: Changed.\n---\n\nB\n",
    )
    built(repo)
    assert "demo: stale report; run python scripts/evals.py run --plugin demo" in problems()
    (repo / "src/demo/evals/hook-after-edit/prompt.md").write_text("---\ntags: []\n---\n\nX\n")
    built(repo)
    assert "demo: hook event after-edit has no case tagged hook:after-edit" in problems()


def test_config_refuses_unknown_keys_and_plugins(repo: Path, capsys) -> None:
    # FS-011.6.7
    built(repo)
    write(repo / "src/evals.yaml", CONFIG.replace("runs: 2", "runs: 2\n  seed: 1"))
    assert evals.main(["check"], root=repo) == 1
    assert "unknown key defaults.seed" in capsys.readouterr().out
    write(
        repo / "src/evals.yaml", CONFIG.replace("plugins: {}", "plugins:\n  nope: {threshold: 1}")
    )
    assert evals.main(["check"], root=repo) == 1
    assert "plugins.nope: no src/nope/plugin.yaml" in capsys.readouterr().out
    write(repo / "src/evals.yaml", CONFIG.replace("plugins: {}", "plugins:\n  demo: {runs: 1}"))
    assert evals.main(["check"], root=repo) == 1
    assert "unknown key plugins.demo.runs" in capsys.readouterr().out


def test_fingerprint_command_prints_the_hash(repo: Path, capsys) -> None:
    assert evals.main(["fingerprint", "demo"], root=repo) == 0
    assert capsys.readouterr().out.strip() == evals.fingerprint(repo, "demo")


def test_scrub_catches_the_user_name() -> None:
    assert evals.leaks(json.dumps({"x": f"/home/{getpass.getuser()}/y"}))


def test_every_plugin_has_cases_and_the_repository_passes(capsys) -> None:
    # FS-011.6.8
    for plugin in (p.parent.name for p in (ROOT / "src").glob("*/plugin.yaml")):
        assert (ROOT / "src" / plugin / "evals").is_dir(), plugin
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "python scripts/evals.py run" in agents
    assert "python scripts/evals.py check" in agents
    assert evals.main(["check"], root=ROOT) == 0, capsys.readouterr().out
