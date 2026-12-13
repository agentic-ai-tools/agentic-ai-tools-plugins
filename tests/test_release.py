from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import release  # noqa: E402

CHANGELOG = """# Changelog

## Unreleased

- `demo` 1.1.0: new thing.
- `other` 0.2.0, `demo` 1.0.1: shared fix.
- `demo` 1.0.0: first release.
"""


def plugin(root: Path, name: str, version: str) -> None:
    (root / "src" / name).mkdir(parents=True)
    (root / "src" / name / "plugin.yaml").write_text(
        f"name: {name}\nversion: {version}\ndescription: D.\n", encoding="utf-8"
    )


def test_only_versions_without_a_tag_are_released(tmp_path: Path) -> None:
    plugin(tmp_path, "demo", "1.1.0")
    plugin(tmp_path, "other", "0.2.0")
    (tmp_path / "src" / "_shared").mkdir()
    (tmp_path / "CHANGELOG.md").write_text(CHANGELOG, encoding="utf-8")

    pending = release.pending(tmp_path, tags={"other-v0.2.0"})

    assert pending == [("demo-v1.1.0", "demo 1.1.0", "- `demo` 1.1.0: new thing.\n")]


def test_notes_take_every_line_naming_that_version(tmp_path: Path) -> None:
    plugin(tmp_path, "demo", "1.0.1")
    (tmp_path / "CHANGELOG.md").write_text(CHANGELOG, encoding="utf-8")

    [(_, _, notes)] = release.pending(tmp_path, tags=set())

    assert notes == "- `other` 0.2.0, `demo` 1.0.1: shared fix.\n"


def test_a_version_missing_from_the_changelog_points_to_it(tmp_path: Path) -> None:
    plugin(tmp_path, "demo", "9.9.9")
    (tmp_path / "CHANGELOG.md").write_text(CHANGELOG, encoding="utf-8")

    [(_, _, notes)] = release.pending(tmp_path, tags=set())

    assert notes == "See CHANGELOG.md.\n"
