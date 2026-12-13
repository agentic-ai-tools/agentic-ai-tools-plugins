"""Create a GitHub release for each plugin version that has no tag yet.

Run on main after CI passes: python scripts/release.py <commit sha>. Needs gh and GH_TOKEN.
A release is tagged <plugin>-v<version>; its notes are the CHANGELOG.md lines naming it.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def pending(root: Path, tags: set[str]) -> list[tuple[str, str, str]]:
    """(tag, title, notes) for every plugin version not yet tagged."""
    changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8").splitlines()
    out = []
    for path in sorted((root / "src").glob("*/plugin.yaml")):
        meta = yaml.safe_load(path.read_text(encoding="utf-8"))
        name, version = meta["name"], str(meta["version"])
        tag = f"{name}-v{version}"
        if tag in tags:
            continue
        lines = [line for line in changelog if f"`{name}` {version}" in line]
        notes = "".join(f"{line}\n" for line in lines) or "See CHANGELOG.md.\n"
        out.append((tag, f"{name} {version}", notes))
    return out


def git_tags(root: Path) -> set[str]:
    run = subprocess.run(["git", "tag"], cwd=root, capture_output=True, text=True, check=True)
    return set(run.stdout.split())


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("usage: release.py <commit sha>", file=sys.stderr)
        return 2
    for tag, title, notes in pending(ROOT, git_tags(ROOT)):
        cmd = ["gh", "release", "create", tag, "--target", argv[0], "--title", title]
        subprocess.run([*cmd, "--notes", notes], cwd=ROOT, check=True)
        print(f"released {tag}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
