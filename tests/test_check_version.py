from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import check_version as cv  # noqa: E402

BASE = {"marketplace": "1.0.0", "plugins": {"demo": "0.5.2", "other": "1.2.0"}}


def head(marketplace: str = "1.0.1", **plugins: str) -> dict:
    return {"marketplace": marketplace, "plugins": {**BASE["plugins"], **plugins}}


def log(version: str, *lines: str) -> str:
    return f"# Changelog\n\n## {version}\n\n" + "".join(f"- {line}\n" for line in lines)


@pytest.mark.parametrize(
    ("new", "level"),
    [("0.5.3", "patch"), ("0.6.0", "minor"), ("1.0.0", "major"), ("0.7.1", None), ("0.5.2", None)],
)
def test_only_the_next_version_has_a_level(new: str, level: str | None) -> None:
    assert cv.level("0.5.2", new) == level


def test_a_changed_plugin_with_the_next_version_passes() -> None:
    changelog = log("1.0.1", "`demo` 0.5.3: fix.")
    assert cv.problems(BASE, head(demo="0.5.3"), {"demo"}, changelog) == []


def test_a_changed_plugin_without_a_bump_fails() -> None:
    [problem] = cv.problems(BASE, head(), {"demo"}, log("1.0.1"))
    assert problem.startswith("demo: changed but still 0.5.2")


def test_a_skipped_version_fails_and_names_the_next_ones() -> None:
    changelog = log("1.1.0", "`demo` 0.7.1: x.")
    [problem] = cv.problems(BASE, head("1.1.0", demo="0.7.1"), {"demo"}, changelog)
    assert problem == "demo: 0.5.2 -> 0.7.1 skips; next is 0.5.3, 0.6.0 or 1.0.0"


def test_a_new_plugin_starts_at_0_1_0_and_needs_a_minor_marketplace_bump() -> None:
    changelog = log("1.0.1", "`fresh` 0.2.0: new.")
    problems = cv.problems(BASE, head(fresh="0.2.0"), {"fresh"}, changelog)
    assert problems == [
        "fresh: a new plugin starts at 0.1.0, not 0.2.0",
        "marketplace: 1.0.0 -> 1.0.1 is a patch; this change needs at least a minor (1.1.0)",
    ]


def test_a_removed_plugin_needs_a_major_marketplace_bump() -> None:
    gone = {"marketplace": "2.0.0", "plugins": {"demo": "0.5.2"}}
    assert cv.problems(BASE, gone, set(), log("2.0.0")) == []
    gone["marketplace"] = "1.1.0"
    [problem] = cv.problems(BASE, gone, set(), log("1.1.0"))
    assert "needs at least a major (2.0.0)" in problem


def test_the_marketplace_must_bump_when_a_plugin_does() -> None:
    changelog = log("1.0.0", "`demo` 0.5.3: fix.")
    [problem] = cv.problems(BASE, head("1.0.0", demo="0.5.3"), {"demo"}, changelog)
    assert problem == "marketplace: changed but still 1.0.0; next is 1.0.1, 1.1.0 or 2.0.0"


def test_the_changelog_needs_a_section_and_a_line_per_bump() -> None:
    problems = cv.problems(BASE, head("1.1.0", demo="0.6.0"), {"demo"}, log("1.0.0"))
    assert problems == ["CHANGELOG.md: no '## 1.1.0' section"]
    problems = cv.problems(BASE, head("1.1.0", demo="0.6.0"), {"demo"}, log("1.1.0", "other"))
    assert problems == ["CHANGELOG.md: '## 1.1.0' has no line naming `demo` 0.6.0"]


def test_a_marketplace_without_a_version_yet_takes_any() -> None:
    first = {"marketplace": None, "plugins": BASE["plugins"]}
    assert cv.problems(first, head("1.1.0"), set(), log("1.1.0")) == []


def git(repo: Path, *args: str) -> str:
    run = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True)
    return run.stdout


def commit(repo: Path, demo: str, market: str, skill: str, note: str = "") -> None:
    data = {"metadata": {"version": market}, "plugins": [{"name": "demo", "version": demo}]}
    for name in (".claude-plugin", ".cursor-plugin"):
        (repo / name).mkdir(exist_ok=True)
        (repo / name / "marketplace.json").write_text(json.dumps(data), encoding="utf-8")
    (repo / "plugins/demo").mkdir(parents=True, exist_ok=True)
    (repo / "plugins/demo/SKILL.md").write_text(skill, encoding="utf-8")
    (repo / "CHANGELOG.md").write_text(log(market, note), encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", f"demo {demo}")


def test_a_stacked_branch_is_checked_against_main_not_its_base(tmp_path: Path) -> None:
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "config", "user.email", "t@example.com")
    git(tmp_path, "config", "user.name", "t")
    commit(tmp_path, "0.5.2", "1.0.0", "v1")
    git(tmp_path, "checkout", "-q", "-b", "wave-1")
    commit(tmp_path, "0.6.0", "1.1.0", "v2", "`demo` 0.6.0: wave 1.")
    assert cv.check(tmp_path, "main") == []
    git(tmp_path, "checkout", "-q", "-b", "wave-2")
    commit(tmp_path, "0.6.0", "1.1.0", "v3", "`demo` 0.6.0: waves 1 and 2.")
    assert cv.check(tmp_path, "main") == []  # inherits wave 1's bump
    commit(tmp_path, "0.7.0", "1.2.0", "v4", "`demo` 0.7.0: bumped again.")
    assert cv.check(tmp_path, "main") == [
        "demo: 0.5.2 -> 0.7.0 skips; next is 0.5.3, 0.6.0 or 1.0.0",
        "marketplace: 1.0.0 -> 1.2.0 skips; next is 1.0.1, 1.1.0 or 2.0.0",
    ]
