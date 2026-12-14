from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import release  # noqa: E402

CHANGELOG = """# Changelog

## 1.1.0

- `demo` 1.1.0: new thing.

## 1.0.0

The baseline.
"""


def repo(root: Path, market: str = "1.1.0") -> Path:
    plugins = [{"name": "demo", "version": "1.1.0"}, {"name": "other", "version": "0.2.0"}]
    data = {"metadata": {"version": market}, "plugins": plugins}
    (root / ".claude-plugin").mkdir()
    (root / ".claude-plugin/marketplace.json").write_text(json.dumps(data), encoding="utf-8")
    (root / "CHANGELOG.md").write_text(CHANGELOG, encoding="utf-8")
    return root


def test_a_merge_releases_the_marketplace_version_with_its_section(tmp_path: Path) -> None:
    rel, tags = release.pending(repo(tmp_path), tags={"other-v0.2.0"}, before=None)
    assert rel == ("v1.1.0", "- `demo` 1.1.0: new thing.\n")
    assert tags == ["demo-v1.1.0"]


def test_a_released_version_is_not_released_again(tmp_path: Path) -> None:
    rel, tags = release.pending(
        repo(tmp_path), tags={"v1.1.0", "demo-v1.1.0", "other-v0.2.0"}, before=None
    )
    assert rel is None and tags == []


def test_a_version_without_a_section_points_to_the_changelog(tmp_path: Path) -> None:
    rel, _ = release.pending(repo(tmp_path, market="9.9.9"), tags=set(), before=None)
    assert rel == ("v9.9.9", "See CHANGELOG.md.\n")


def test_a_merge_tags_only_the_plugin_versions_it_bumped(tmp_path: Path) -> None:
    # Runs of quick merges overlap: each tags its own bumps, so none is skipped or doubled.
    before = {"marketplace": "1.0.0", "plugins": {"demo": "1.0.0", "other": "0.2.0"}}
    _, tags = release.pending(repo(tmp_path), tags=set(), before=before)
    assert tags == ["demo-v1.1.0"]


def test_a_stack_landing_as_several_commits_is_checked_from_before_its_version(
    tmp_path: Path,
) -> None:
    def commit(market: str, msg: str) -> str:
        data = {"metadata": {"version": market}, "plugins": [{"name": "demo", "version": market}]}
        path = tmp_path / ".claude-plugin/marketplace.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")
        git = ["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@t"]
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run([*git, "commit", "--allow-empty", "-qm", msg], check=True)
        return subprocess.run(
            [*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True
        ).stdout.strip()

    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    commit("1.0.0", "first release")
    old_main = commit("1.1.0", "released 1.1.0")
    commit("1.2.0", "lower pull request of the stack")
    commit("1.2.0", "upper pull request of the stack")
    assert release.base(tmp_path) == old_main
