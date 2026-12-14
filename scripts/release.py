"""Release the commit main is at: python scripts/release.py <commit sha>. Needs gh and GH_TOKEN.

One GitHub release per merge, tagged v<marketplace version>, with that version's CHANGELOG.md
section as notes, and a <plugin>-v<version> tag for each plugin version not tagged yet.
Before releasing, the versions are checked against the commit main was at before the merge.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from check_version import MARKETPLACE, check, git, section, state

ROOT = Path(__file__).resolve().parent.parent


def pending(
    root: Path, tags: set[str], before: dict | None
) -> tuple[tuple[str, str] | None, list[str]]:
    """((release tag, notes) or None when released already, plugin tags still to create).

    before is the marketplace state before the merge. Only versions bumped since then are
    tagged, so overlapping runs of quick merges never tag the same version. All are tagged
    when before has no marketplace version yet: the first release.
    """
    head = state((root / MARKETPLACE).read_text(encoding="utf-8"))
    version = head["marketplace"]
    release = None
    if f"v{version}" not in tags:
        notes = section((root / "CHANGELOG.md").read_text(encoding="utf-8"), version)
        release = (f"v{version}", f"{notes.strip()}\n" if notes else "See CHANGELOG.md.\n")
    first = before is None or before["marketplace"] is None
    plugin_tags = [
        f"{name}-v{v}"
        for name, v in sorted(head["plugins"].items())
        if first or before["plugins"].get(name) != v
    ]
    return release, [tag for tag in plugin_tags if tag not in tags]


def base(root: Path) -> str:
    """The last commit on main's first-parent line whose marketplace version differs from HEAD's.

    A stack of pull requests can land as several commits in one push, so HEAD^1 may already
    carry the new version; the commit before that version appeared is what the merge started from.
    """
    head = state(git(root, "show", f"HEAD:{MARKETPLACE}"))["marketplace"]
    for sha in git(root, "rev-list", "--first-parent", "HEAD").split()[1:]:
        if state(git(root, "show", f"{sha}:{MARKETPLACE}"))["marketplace"] != head:
            return sha
    return "HEAD^1"


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("usage: release.py <commit sha>", file=sys.stderr)
        return 2
    sha = argv[0]
    start = base(ROOT)
    before = state(git(ROOT, "show", f"{start}:{MARKETPLACE}"))
    release, plugin_tags = pending(ROOT, set(git(ROOT, "tag").split()), before)
    if release:
        problems = check(ROOT, start)
        if problems:
            print(f"not released: versions are not the next ones after {start}", file=sys.stderr)
            print("\n".join(problems), file=sys.stderr)
            return 1
        tag, notes = release
        cmd = ["gh", "release", "create", tag, "--target", sha, "--title", tag, "--notes", notes]
        subprocess.run(cmd, cwd=ROOT, check=True)
        print(f"released {tag}")
    for tag in plugin_tags:
        ref = ["-f", f"ref=refs/tags/{tag}", "-f", f"sha={sha}"]
        subprocess.run(
            ["gh", "api", "--silent", "repos/{owner}/{repo}/git/refs", *ref], cwd=ROOT, check=True
        )
        print(f"tagged {tag}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
