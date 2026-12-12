"""Checks for the feature-spec user guide (FS-006)."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # keep src/ free of __pycache__
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src/feature-spec/scripts"))
import spec_tool as st  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
GUIDE_PATH = ROOT / "src/feature-spec/README.md"
GUIDE = GUIDE_PATH.read_text(encoding="utf-8") if GUIDE_PATH.exists() else ""
SECTIONS = dict(
    (part.split("\n", 1)[0].strip(), part.split("\n", 1)[-1])
    for part in re.split(r"^## ", GUIDE, flags=re.M)[1:]
)
ALLOWED = (
    "https://github.com/agentic-ai-tools/agentic-ai-tools-plugins",
    "https://docs.claude.com/",
    "https://code.claude.com/",
    "https://cursor.com/",
)


def fences(text: str, lang: str = "") -> list[str]:
    return re.findall(rf"^```{lang}[^\n]*\n(.*?)^```", text, flags=re.M | re.S)


# FS-006.6.2
def test_guide_has_the_sections_in_order():
    assert list(SECTIONS) == [
        "Install",
        "How it works",
        "Single-repository flow",
        "Multi-repository flow",
        "Workspace layout",
        "Commands",
        "Troubleshooting",
    ]


# FS-006.6.3
def test_each_flow_has_steps_and_a_diagram():
    for name in ("Single-repository flow", "Multi-repository flow"):
        section = SECTIONS[name]
        assert re.search(r"^1\. ", section, flags=re.M)
        diagrams = fences(section, "mermaid")
        assert diagrams and diagrams[0].lstrip().startswith("flowchart")
    single = SECTIONS["Single-repository flow"]
    for word in ("Approve", "Request changes", "Plan now", "Verify", "Review", "Next wave", "Ship"):
        assert word in single
    multi = SECTIONS["Multi-repository flow"]
    assert "x-fs-depends-on" in multi and "<repo>@<version>" in multi


# FS-006.6.4
def test_workspace_layout_covers_siblings_settings_access_and_worktrees():
    layout = SECTIONS["Workspace layout"]
    for needle in (
        "-design",
        "-contracts",
        "AGENTS.md",
        "spec-tool.json",
        "--add-dir",
        "additionalDirectories",
        "acme-api-fs-012",
    ):
        assert needle in layout


# FS-006.6.5
def test_commands_table_matches_the_tool():
    tool = ROOT / "src/feature-spec/scripts/spec_tool.py"
    out = subprocess.run(
        [sys.executable, str(tool), "--help"], capture_output=True, text=True, check=True
    ).stdout
    commands = set(re.search(r"\{([a-z,]+)\}", out).group(1).split(","))
    listed = set(re.findall(r"^\| `([a-z]+)` \|", SECTIONS["Commands"], flags=re.M))
    assert listed == commands


# FS-006.6.6
def test_troubleshooting_covers_the_known_failures():
    trouble = SECTIONS["Troubleshooting"]
    for needle in ("origin", "design: none", "origin/main", "approved", "coverage", "PATH"):
        assert needle in trouble


# FS-006.6.7
def test_links_are_public_and_examples_use_placeholders():
    for target in re.findall(r"\]\(([^)\s]+)\)", GUIDE):
        assert not re.match(r"[a-z]+:", target) or target.startswith(ALLOWED), target
    tree = fences(SECTIONS["Workspace layout"])[0]
    names = [line[4:].rstrip("/") for line in tree.splitlines() if line[:4] in ("├── ", "└── ")]
    assert names and all(n.startswith("acme-") for n in names)


# FS-006.6.8
def test_root_readme_links_to_the_guide():
    assert "plugins/feature-spec/README.md" in (ROOT / "README.md").read_text(encoding="utf-8")


# FS-005.6.2
def test_guide_workspace_layout_works_from_a_worktree(tmp_path: Path) -> None:
    for name in ("acme-api", "acme-design", "acme-contracts", "acme-api-fs-012"):
        (tmp_path / name).mkdir()
    (tmp_path / "acme-design/map.md").write_text("| `acme-api` | the API |\n", encoding="utf-8")
    out = st.cmd_design(tmp_path / "acme-api-fs-012")
    assert f"design: {tmp_path / 'acme-design'}" in out
    assert f"context: {tmp_path / 'acme-contracts'}" in out
    assert (
        "repo: acme-api-fs-012" in out and "no mention of acme-api-fs-012" in out
    )  # as the guide says
