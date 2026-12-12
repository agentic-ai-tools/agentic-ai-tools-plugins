"""Text checks for the feature-spec skills' in-chat steps (FS-007)."""

from __future__ import annotations

import re
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / "src/feature-spec/skills"
WRITE = (SKILLS / "write-spec/SKILL.md").read_text(encoding="utf-8")
PLAN = (SKILLS / "plan-spec/SKILL.md").read_text(encoding="utf-8")


def steps(text: str) -> list[str]:
    """The numbered steps of a skill, each with its continuation lines."""
    return re.split(r"\n(?=\d+\. \*\*)", text.split("## Steps", 1)[1])[1:]


def first(items: list[str], needle: str) -> int:
    return next(i for i, s in enumerate(items) if needle in s)


# FS-007.6.1
def test_review_opens_index_and_spec():
    for needle in ("docs/features/index.md", "TERM_PROGRAM", "code -r", "cursor -r"):
        assert needle in WRITE
    assert "Markdown link" in WRITE


# FS-007.6.2
def test_review_question_sits_between_check_and_approve():
    assert "`Approve`" in WRITE and "`Request changes`" in WRITE
    items = steps(WRITE)
    review = first(items, "`Request changes`")
    assert first(items, "Run `ST check`") < review < first(items, "`ST approve")


# FS-007.6.4
def test_approve_offers_next_step():
    for choice in ("`Plan now`", "`Show plan prompts`", "`Later`"):
        assert choice in WRITE


# FS-007.6.5
def test_plan_now_switches_mode_or_falls_back():
    for needle in ("`Plan now`", "EnterPlanMode", "Shift+Tab", "Plan mode in Cursor"):
        assert needle in PLAN


# FS-007.6.6
def test_later_prints_resume_line_and_branch():
    both = WRITE + PLAN
    assert "/feature-spec:plan-spec" in both
    assert "current branch" in both


AFTER_BUILD = PLAN.partition("## After the build")[2].split("\n## ", 1)[0]  # "" if missing


def bullet(name: str) -> str:
    return next(line for line in AFTER_BUILD.splitlines() if line.startswith(f"- **`{name}`"))


# FS-008.6.1
def test_after_the_build_offers_the_choices():
    for choice in ("`Verify`", "`Review`", "`Next wave`", "`Ship`"):
        assert choice in AFTER_BUILD
    assert "only when a code-review skill is available" in AFTER_BUILD


# FS-008.6.2
def test_verify_reads_coverage():
    for needle in ("`ST coverage", "`missing`", "`manual`"):
        assert needle in bullet("Verify")


# FS-008.6.3
def test_review_prefers_ponytail_and_uses_the_merge_base():
    assert "ponytail-review" in bullet("Review")
    assert "merge base with origin's default branch" in bullet("Review")


# FS-008.6.4
def test_next_wave_checks_sibling_claims():
    for needle in ("`ST claims`", "`STALE`", "`Wait`", "`Continue anyway`"):
        assert needle in bullet("Next wave")


# FS-008.6.7
def test_ship_replaces_next_wave_only_at_the_end():
    assert "`Ship` replaces `Next wave` only" in AFTER_BUILD
    assert "integration" in AFTER_BUILD and "non-stale claim" in AFTER_BUILD
