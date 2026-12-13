from __future__ import annotations

import json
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
    rel, tags = release.pending(repo(tmp_path), tags={"other-v0.2.0"})
    assert rel == ("v1.1.0", "- `demo` 1.1.0: new thing.\n")
    assert tags == ["demo-v1.1.0"]


def test_a_released_version_is_not_released_again(tmp_path: Path) -> None:
    rel, tags = release.pending(repo(tmp_path), tags={"v1.1.0", "demo-v1.1.0", "other-v0.2.0"})
    assert rel is None and tags == []


def test_a_version_without_a_section_points_to_the_changelog(tmp_path: Path) -> None:
    rel, _ = release.pending(repo(tmp_path, market="9.9.9"), tags=set())
    assert rel == ("v9.9.9", "See CHANGELOG.md.\n")
