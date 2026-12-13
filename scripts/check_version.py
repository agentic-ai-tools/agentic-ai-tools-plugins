"""Fail unless every changed plugin, and the marketplace, has exactly the next version.

python scripts/check_version.py --base origin/main

Versions are compared with the base (main), never with a stacked branch's parent, so a
feature built across several branches bumps once. Each new version needs a line in the
CHANGELOG.md section for the new marketplace version.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARKETPLACE = ".claude-plugin/marketplace.json"
LEVELS = ("patch", "minor", "major")


def parse(version: str) -> tuple[int, int, int]:
    major, minor, patch = (int(part) for part in version.split("."))
    return major, minor, patch


def nexts(version: str) -> dict[str, str]:
    major, minor, patch = parse(version)
    return {
        "patch": f"{major}.{minor}.{patch + 1}",
        "minor": f"{major}.{minor + 1}.0",
        "major": f"{major + 1}.0.0",
    }


def level(old: str, new: str) -> str | None:
    """patch, minor or major when new is the next version after old, else None."""
    return next((name for name, version in nexts(old).items() if version == new), None)


def state(marketplace_json: str) -> dict:
    data = json.loads(marketplace_json)
    return {
        "marketplace": data.get("metadata", {}).get("version"),
        "plugins": {p["name"]: str(p["version"]) for p in data["plugins"]},
    }


def section(changelog: str, version: str) -> str | None:
    head, found, rest = changelog.partition(f"\n## {version}\n")
    return rest.split("\n## ", 1)[0] if found else None


def step(name: str, old: str, new: str) -> tuple[str | None, str | None]:
    """(level, problem) for a version that must move from old to its next value."""
    options = nexts(old)
    choices = f"next is {options['patch']}, {options['minor']} or {options['major']}"
    if new == old:
        return None, f"{name}: changed but still {old}; {choices}"
    found = level(old, new)
    return found, None if found else f"{name}: {old} -> {new} skips; {choices}"


def problems(
    base: dict, head: dict, changed: set[str], changelog: str, market_changed: bool = False
) -> list[str]:
    out: list[str] = []
    bumps: dict[str, str] = {}
    need = 2 if set(base["plugins"]) - set(head["plugins"]) else -1  # a removed plugin: major
    for name in sorted(changed & set(head["plugins"])):
        new = head["plugins"][name]
        if name not in base["plugins"]:
            need = max(need, 1)  # a new plugin: minor
            if new == "0.1.0":
                bumps[name] = new
            else:
                out.append(f"{name}: a new plugin starts at 0.1.0, not {new}")
            continue
        found, problem = step(name, base["plugins"][name], new)
        if problem:
            out.append(problem)
        else:
            bumps[name], need = new, max(need, LEVELS.index(found))

    old, new = base["marketplace"], head["marketplace"]
    if old != new or need >= 0 or market_changed:
        if old is not None:  # None: the first versioned marketplace takes any version
            found, problem = step("marketplace", old, new)
            if problem:
                out.append(problem)
            elif LEVELS.index(found) < need:
                wanted = LEVELS[need]
                out.append(
                    f"marketplace: {old} -> {new} is a {found}; this change needs at least"
                    f" a {wanted} ({nexts(old)[wanted]})"
                )
        notes = section(changelog, new)
        if notes is None:
            out.append(f"CHANGELOG.md: no '## {new}' section")
        else:
            out += [
                f"CHANGELOG.md: '## {new}' has no line naming `{name}` {version}"
                for name, version in bumps.items()
                if f"`{name}` {version}" not in notes
            ]
    return out


def git(root: Path, *args: str) -> str:
    run = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True)
    return run.stdout


def check(root: Path, base_ref: str) -> list[str]:
    """Problems with the working tree's versions against base_ref (main's tip)."""
    fork = git(root, "merge-base", base_ref, "HEAD").strip()  # changes made on this branch only
    diff = git(root, "diff", "--name-only", fork, "--", "plugins", ".claude-plugin").split()
    changed = {path.split("/")[1] for path in diff if path.startswith("plugins/")}
    return problems(
        state(git(root, "show", f"{base_ref}:{MARKETPLACE}")),
        state((root / MARKETPLACE).read_text(encoding="utf-8")),
        changed,
        (root / "CHANGELOG.md").read_text(encoding="utf-8"),
        market_changed=MARKETPLACE in diff,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", default="origin/main", help="the branch releases come from")
    args = parser.parse_args(argv)
    found = check(ROOT, args.base)
    for problem in found:
        print(problem, file=sys.stderr)
    if not found:
        print(f"versions are the next ones after {args.base}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
