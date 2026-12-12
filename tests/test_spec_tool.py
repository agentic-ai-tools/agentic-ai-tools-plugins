from __future__ import annotations

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

# reservations are commits; give them an identity and keep a developer's signing config out
os.environ.update(
    GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
    GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com",
    GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="commit.gpgsign", GIT_CONFIG_VALUE_0="false",
)  # fmt: skip

sys.dont_write_bytecode = True  # keep src/ free of __pycache__
SRC = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC / "feature-spec/scripts"))
sys.path.insert(0, str(SRC / "okf-design/skills/okf-check"))
import check_okf  # noqa: E402
import spec_tool as st  # noqa: E402

BODY = """
# {id} Example

Original prompt: [{id} prompt](prompts/{id}.md).

## 1. Context

Customers need it. Design: `acme-design:products/x.md`.

## 2. Scope

### In scope

- The thing.

### Out of scope

- Billing, spec in `acme-billing`.

## 3. Requirements

- **{id}.3.1** The service stores the thing.
- **{id}.3.2** The service returns the thing.

## 4. Design

A table and an endpoint.

## 5. Security and reliability

Tenant from the token.

## 6. Acceptance criteria

- **{id}.6.1** Verifies {id}.3.1 and {id}.3.2. A stored thing is returned.

## 7. Decomposition and dependencies

None.

## 8. Open questions

None.

## 9. Deprecations

None.

## 10. Changelog

- 2026-11-26: created.
"""


def git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def make_repo(tmp: Path, name: str = "acme-api", origin: Path | None = None) -> Path:
    if origin is None:
        origin = tmp / "origin.git"
        git(tmp, "init", "--bare", "-q", str(origin))
    repo = tmp / name
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")  # new leaves the default branch (FS-004.3.1)
    git(repo, "remote", "add", "origin", str(origin))
    return repo


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    return make_repo(tmp_path)


def new(root: Path, *titles: str, parent: str = "") -> list[Path]:
    prompt = (
        root.parent / f"{root.name}-prompt.txt"
    )  # one per clone: the race test runs two at once
    prompt.write_text("Build the thing. ```code``` and [a](b).\n", encoding="utf-8")
    return st.cmd_new(root, list(titles), prompt, parent, log=lambda line: None)


def fill(path: Path, status: str = "approved", depends: str = "[]", parent: str = "") -> None:
    sid = path.name[:6]
    text = path.read_text(encoding="utf-8")
    head = text[: text.index("\n---\n", 4) + 5]
    head = head.replace("x-fs-status: draft", f"x-fs-status: {status}")
    head = head.replace(
        "TODO: one sentence that says what this feature lets someone do.", "Does it."
    )
    head = head.replace("x-fs-depends-on: []", f"x-fs-depends-on: {depends}")
    path.write_text(head + BODY.replace("{id}", sid), encoding="utf-8")
    st.cmd_reindex(path.parents[2])


def test_new_writes_okf_docs_that_pass_both_checkers(repo: Path) -> None:
    paths = new(repo, "First thing")
    assert [p.name for p in paths] == ["FS-001-first-thing.md"]
    assert (repo / "docs/features/prompts/FS-001.md").exists()
    assert st.UNION_ATTR in (repo / ".gitattributes").read_text(encoding="utf-8")
    assert st.check_all(repo) == []
    assert check_okf.check(repo / "docs") == []


def test_ids_never_collide_across_clones(tmp_path: Path) -> None:
    a = make_repo(tmp_path, "a")
    b = make_repo(tmp_path, "b", origin=tmp_path / "origin.git")
    (tmp_path / "a" / "x").mkdir()  # make the two trees differ
    with ThreadPoolExecutor(2) as pool:
        got = list(pool.map(lambda r: new(r, "One", "Two", "Three"), [a, b]))
    ids = [p.name[:6] for paths in got for p in paths]
    assert len(set(ids)) == 6
    assert sorted(ids) == [f"FS-00{n}" for n in range(1, 7)]


def test_new_fails_without_origin(tmp_path: Path) -> None:
    repo = tmp_path / "solo"
    repo.mkdir()
    git(repo, "init", "-q")
    with pytest.raises(st.ToolError, match="only online"):
        new(repo, "Nope")


def test_approved_spec_passes_and_its_rules_are_enforced(repo: Path) -> None:
    (path,) = new(repo, "Thing")
    fill(path)
    assert st.check_all(repo) == []
    text = path.read_text(encoding="utf-8")
    broken = (
        text.replace("None.\n\n## 9.", "Who owns it?\n\n## 9.")
        .replace("A stored thing", "TODO a stored thing")
        .replace("Verifies FS-001.3.1 and FS-001.3.2.", "Cites FS-009.3.1.")
        .replace("- **FS-001.3.2**", "- **FS-001.4.2**")
    )
    path.write_text(broken, encoding="utf-8")
    problems = "\n".join(st.check_all(repo))
    assert "Open questions 'None.'" in problems
    assert "no TODO left" in problems
    assert "reference FS-009.3.1 does not exist" in problems
    assert "criterion FS-001.6.1 cites no requirement" in problems
    assert "requirement FS-001.3.1 has no acceptance criterion" in problems
    assert "item FS-001.4.2 must start with FS-001.3." in problems


def test_deprecate_marks_both_specs(repo: Path) -> None:
    old, newer = new(repo, "Old", "Newer")
    fill(old)
    fill(newer)
    st.cmd_deprecate(repo, "FS-002.3.1", ["FS-001.3.1"])
    assert "> Deprecated by [FS-002.3.1](FS-002-newer.md)" in old.read_text(encoding="utf-8")
    assert "x-fs-deprecates: [FS-001.3.1]" in newer.read_text(encoding="utf-8")
    specs, _ = st.load_specs(repo)
    assert specs["FS-001"].items["FS-001.3.1"].deprecated_by == "FS-002.3.1"
    # FS-001.6.1 still cites the deprecated FS-001.3.1, so FS-001.3.2 keeps its criterion
    assert st.check_all(repo) == []
    assert "  FS-001.3.1 " not in st.cmd_index(repo)
    with pytest.raises(st.ToolError, match="already deprecated"):
        st.cmd_deprecate(repo, "FS-002.3.2", ["FS-001.3.1"])
    newer.write_text(
        newer.read_text(encoding="utf-8").replace("[FS-001.3.1]", "[]"), encoding="utf-8"
    )
    assert any("does not list it" in p for p in st.check_all(repo))


def test_index_drift_is_reported_and_reindex_fixes_it(repo: Path) -> None:
    (path,) = new(repo, "Thing")
    fill(path)
    path.write_text(
        path.read_text(encoding="utf-8").replace("Does it.", "Does more."), encoding="utf-8"
    )
    assert any("index description differs" in p for p in st.check_all(repo))
    st.cmd_reindex(repo)
    assert st.check_all(repo) == []


def test_base_reports_deleted_items(repo: Path) -> None:
    (path,) = new(repo, "Thing")
    fill(path)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "x")
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("- **FS-001.3.2** The service returns the thing.\n", ""))
    assert any("item FS-001.3.2 deleted since HEAD" in p for p in st.check_all(repo, "HEAD"))


def test_hook_path_filter(repo: Path, tmp_path: Path) -> None:
    (path,) = new(repo, "Thing")
    path.write_text(path.read_text(encoding="utf-8").replace("type: Capability", "type: X"))
    assert st.cmd_check(repo, [str(tmp_path / "README.md")], None) == []
    assert any("type must be Capability" in p for p in st.cmd_check(repo, [str(path)], None))


def test_plan_orders_children_into_waves(repo: Path) -> None:
    (parent,) = new(repo, "Parent")
    a, b, c = new(repo, "A", "B", "C", parent="FS-001")
    for p in (parent, a, c):
        fill(p)
    fill(b, depends="[FS-002]")
    out = st.cmd_plan(repo, "FS-001")
    assert out.index("## Wave 1") < out.index("### FS-002") < out.index("### FS-004")
    assert out.index("## Wave 2") < out.index("### FS-003")
    assert "Requirements to implement: FS-003.3.1, FS-003.3.2" in out
    assert "References: acme-design:products/x.md" in out
    assert "Parent spec: FS-001" in out
    c.write_text(c.read_text(encoding="utf-8").replace("status: approved", "status: draft"))
    with pytest.raises(st.ToolError, match="not approved: FS-004"):
        st.cmd_plan(repo, "FS-001")


def test_plan_rejects_cycles(repo: Path) -> None:
    (parent,) = new(repo, "Parent")
    a, b = new(repo, "A", "B", parent="FS-001")
    fill(parent)
    fill(a, depends="[FS-003]")
    fill(b, depends="[FS-002]")
    with pytest.raises(st.ToolError, match="cycle"):
        st.cmd_plan(repo, "FS-001")


def test_design_found_from_agents_md_and_by_sibling_name(tmp_path: Path) -> None:
    root = tmp_path / "acme-api"
    root.mkdir()
    design = tmp_path / "acme-design"
    (design / "eng").mkdir(parents=True)
    (design / "eng/map.md").write_text("| `acme-api` | the API |\n", encoding="utf-8")
    assert st.find_design(root) == design
    assert "eng/map.md:1: | `acme-api` | the API |" in st.cmd_design(root)
    other = tmp_path / "plans"
    other.mkdir()
    (root / "AGENTS.md").write_text("Design: in `plans-design`.\n", encoding="utf-8")
    assert st.find_design(root) == design  # named folder missing, falls back to sibling
    (tmp_path / "plans-design").mkdir()
    assert st.find_design(root) == tmp_path / "plans-design"
    assert st.cmd_design(tmp_path / "plans") == "design: none"


def test_parent_criteria_may_cite_child_requirements_and_sections(repo: Path) -> None:
    (parent,) = new(repo, "Parent")
    (child,) = new(repo, "Child", parent="FS-001")
    (other,) = new(repo, "Other")
    for p in (parent, child, other):
        fill(p)
    text = parent.read_text(encoding="utf-8")
    text = text.replace(
        "- **FS-001.3.1** The service stores the thing.\n"
        "- **FS-001.3.2** The service returns the thing.\n",
        "Held by the child specs.\n",
    ).replace("Verifies FS-001.3.1 and FS-001.3.2.", "Verifies FS-002.3.1.")
    parent.write_text(text.replace("Customers need it.", "See FS-002.4."), encoding="utf-8")
    assert st.check_all(repo) == []
    out = st.cmd_plan(repo, "FS-001")
    assert out.index("## Integration") > out.index("### FS-002")
    assert "acceptance criteria: FS-001.6.1" in out
    parent.write_text(
        parent.read_text(encoding="utf-8").replace("FS-002.3.1.", "FS-003.3.1. See FS-002.11."),
        encoding="utf-8",
    )
    problems = "\n".join(st.check_all(repo))
    assert "criterion FS-001.6.1 cites no requirement" in problems  # FS-003 is not a child
    assert "reference FS-002.11 does not exist" in problems


def test_reservation_does_not_publish_the_hostname(repo: Path) -> None:
    import socket

    new(repo, "Thing")
    log = subprocess.run(
        ["git", "--git-dir", str(repo.parent / "origin.git"), "log", "--format=%B",
         "refs/feature-specs/FS-001"],
        capture_output=True, text=True, check=True,
    ).stdout  # fmt: skip
    assert "reserve FS-001 Thing" in log
    assert socket.gethostname() not in log


def test_child_without_prompt_links_the_parent_prompt(repo: Path) -> None:
    new(repo, "Parent")
    (child,) = st.cmd_new(repo, ["Child"], None, "FS-001")
    (grandchild,) = st.cmd_new(repo, ["Grandchild"], None, "FS-002")
    assert not (repo / "docs/features/prompts/FS-002.md").exists()
    assert "(prompts/FS-001.md)" in grandchild.read_text(encoding="utf-8")
    assert "FS-002" not in (repo / "docs/features/prompts/index.md").read_text(encoding="utf-8")
    assert st.check_all(repo) == []
    with pytest.raises(st.ToolError, match="--prompt-file is required"):
        st.cmd_new(repo, ["Orphan"], None, "")


def test_new_keeps_existing_docs_in_docs_index(repo: Path) -> None:
    (repo / "docs").mkdir()
    (repo / "docs/threat-model.md").write_text(
        '---\ntype: Reference\ntitle: "Threat model"\ndescription: "STRIDE rows."\n---\n\n# TM\n',
        encoding="utf-8",
    )
    new(repo, "Thing")
    index = (repo / "docs/index.md").read_text(encoding="utf-8")
    assert "* [Threat model](threat-model.md) - STRIDE rows." in index
    assert "features/index.md" in index
    assert check_okf.check(repo / "docs") == []


def test_plan_carries_contracts_externals_shared_files_and_branch_warning(repo: Path) -> None:
    (repo.parent / "acme-contracts").mkdir()
    (parent,) = new(repo, "Parent")
    a, b = new(repo, "A", "B", parent="FS-001")
    fill(parent, depends="[acme-contracts@v0.1.0]")
    for p in (a, b):
        fill(p)
        text = p.read_text(encoding="utf-8").replace(
            "Design: `acme-design:products/x.md`.",
            "Design: `acme-design:products/x.md`, contract `acme-contracts:openapi/api.yaml`, "
            "see `https://example.com/a.html`.",
        )
        p.write_text(
            text.replace("A table and an endpoint.", "Edits `app/main.py`, pins `v0.1.0`.")
        )
    assert st.check_all(repo) == []
    out = st.cmd_plan(repo, "FS-001")
    assert "References: acme-contracts:openapi/api.yaml, acme-design:products/x.md" in out
    assert "acme-contracts is a sibling checkout at ../acme-contracts." in out
    assert "acme-design was not found next to this repository" in out
    assert "External prerequisites, released before this wave: acme-contracts@v0.1.0" in out
    assert "Shared files in wave 1: `app/main.py` (FS-002, FS-003)" in out
    assert "`v0.1.0` (" not in out and "https" not in out
    assert out.startswith("# Planning prompts for FS-001\n\nWARNING: the spec files differ")
    assert "red-then-green" in out and "claims`" in out and "release FS-002`" in out
    assert (
        out.count("Stop and ask the user before planning further") == 3
    )  # two leaf prompts and the integration prompt
    assert "blast radius" in out and "cost against benefit" in out
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "x")
    git(repo, "push", "-q", "origin", "HEAD:main")
    git(repo, "fetch", "-q", "origin")
    assert "WARNING" not in st.cmd_plan(repo, "FS-001")
    (repo / "docs/features/notes.md").write_text("new\n", encoding="utf-8")
    assert "WARNING" not in st.cmd_plan(repo, "FS-001")  # not one of the planned specs
    assert st.off_main(repo, ["docs/features/notes.md"])  # untracked is not on main either


def test_deprecate_within_the_same_spec(repo: Path) -> None:
    (path,) = new(repo, "Thing")
    fill(path)
    text = path.read_text(encoding="utf-8").replace(
        "- **FS-001.3.2** The service returns the thing.\n",
        "- **FS-001.3.2** The service returns the thing.\n"
        "- **FS-001.3.3** The service returns the thing fast.\n",
    )
    path.write_text(text.replace("and FS-001.3.2.", "FS-001.3.2 and FS-001.3.3."))
    st.cmd_deprecate(repo, "FS-001.3.3", ["FS-001.3.2"])
    text = path.read_text(encoding="utf-8")
    assert "> Deprecated by [FS-001.3.3](FS-001-thing.md)" in text
    assert "x-fs-deprecates: [FS-001.3.2]" in text
    assert st.check_all(repo) == []
    with pytest.raises(st.ToolError, match="itself"):
        st.cmd_deprecate(repo, "FS-001.3.1", ["FS-001.3.1"])


def test_ship_marks_the_family_implemented(repo: Path) -> None:
    (parent,) = new(repo, "Parent")
    (child,) = new(repo, "Child", parent="FS-001")
    fill(parent)
    fill(child, status="draft")
    with pytest.raises(st.ToolError, match="not approved: FS-002"):
        st.cmd_ship(repo, "FS-001")
    fill(child)
    cover(repo, "FS-001.6.1", "FS-002.6.1")
    assert st.cmd_ship(repo, "FS-001") == ["FS-001", "FS-002"]
    for p in (parent, child):
        text = p.read_text(encoding="utf-8")
        assert "x-fs-status: implemented" in text
        assert text.rstrip().endswith(": implemented.")
    assert st.check_all(repo) == []


def test_claims_are_shared_exclusive_and_released(tmp_path: Path) -> None:
    import shutil
    import socket

    a = make_repo(tmp_path, "a")
    b = make_repo(tmp_path, "b", origin=tmp_path / "origin.git")
    for path in new(a, "X", "Y"):
        fill(path)  # claim needs approved specs; both clones see the same files
    shutil.copytree(a / "docs", b / "docs")
    assert st.cmd_claims(b) == ["no claims"]
    st.cmd_claim(a, "FS-001", ["app/main.py", "app/x.py"])
    with pytest.raises(st.ToolError, match="FS-001 is already claimed: FS-001 on"):
        st.cmd_claim(b, "FS-001", ["app/y.py"])
    st.cmd_claim(b, "FS-002", ["app/main.py"])
    seen = st.cmd_claims(b)
    assert any(c.startswith("FS-001 on ") and c.endswith("app/main.py, app/x.py") for c in seen)
    assert "OVERLAP app/main.py: FS-001, FS-002" in seen
    assert socket.gethostname() not in "\n".join(seen)
    st.cmd_release(a, ["FS-001"])
    assert [c[:6] for c in st.cmd_claims(b)] == ["FS-002"]


def test_design_lists_context_repos_and_prefers_role_rows(tmp_path: Path) -> None:
    root = tmp_path / "acme-web-api"
    root.mkdir()
    (tmp_path / "acme-contracts").mkdir()
    (tmp_path / "acme-web").mkdir()  # a prefix folder nothing names
    design = tmp_path / "acme-design"
    design.mkdir()
    (design / "a.md").write_text(
        "Check acme-web-api with gh repo list.\n| `acme-web-api` | the API |\n", encoding="utf-8"
    )
    (root / "AGENTS.md").write_text("Run `..` from `.`; uses `acme-contracts`.\n", encoding="utf-8")
    out = st.cmd_design(root)
    assert f"context: {tmp_path / 'acme-contracts'}" in out
    assert out.count("context:") == 1
    assert "| `acme-web-api` | the API |" in out and "gh repo list" not in out


def test_cli_new_child_without_prompt_and_ship(repo: Path) -> None:
    (parent,) = new(repo, "Parent")
    assert st.main(["--root", str(repo), "new", "--title", "Child", "--parent", "FS-001"]) == 0
    fill(parent)
    fill(next((repo / "docs/features").glob("FS-002-*.md")))
    cover(repo, "FS-001.6.1", "FS-002.6.1")
    assert st.main(["--root", str(repo), "ship", "FS-001"]) == 0
    assert st.main(["--root", str(repo), "ship", "FS-001"]) == 1  # already implemented


# ---------- FS-001 ----------


def claim_refs(root: Path) -> str:
    return subprocess.run(
        ["git", "ls-remote", "origin", "refs/feature-specs/claims/*"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def test_unknown_spec_reference_says_what_to_cite(repo: Path) -> None:  # FS-001.6.9
    (path,) = new(repo, "Thing")
    fill(path)
    text = path.read_text(encoding="utf-8")
    path.write_text(
        text.replace("The service returns the thing.", "As FS-020.3.8 says. See FS-001.3.99."),
        encoding="utf-8",
    )
    problems = st.check_all(repo)
    assert "cite the design or contract file" in next(p for p in problems if "FS-020.3.8" in p)
    assert "cite the design" not in next(p for p in problems if "FS-001.3.99" in p)


def test_draft_items_must_not_name_a_dependency_version(repo: Path) -> None:  # FS-001.6.6
    (path,) = new(repo, "Thing")
    fill(path, status="draft", depends="[acme-contracts@v0.5.0]")
    text = (
        path.read_text(encoding="utf-8")
        .replace("The service stores the thing.", "Responses validate against 0.5.0.")
        .replace("The service returns the thing.", "Fixtures match 10.5.0.")
        .replace("A stored thing is returned.", "The pinned v0.5.0 is used.")
    )
    path.write_text(text, encoding="utf-8")
    found = [p for p in st.check_all(repo) if "x-fs-depends-on" in p]
    assert len(found) == 2
    assert any("FS-001.3.1" in p for p in found) and any("FS-001.6.1" in p for p in found)
    path.write_text(text.replace("x-fs-status: draft", "x-fs-status: approved"), encoding="utf-8")
    assert not [p for p in st.check_all(repo) if "x-fs-depends-on" in p]


def test_add_appends_the_next_item_on_its_own_line(repo: Path, capsys) -> None:  # FS-001.6.7
    (path,) = new(repo, "Thing")
    fill(path, status="draft")
    extra = (
        "- **FS-001.6.2** Verifies FS-001.3.1. Two.\n"
        "- **FS-001.6.3** Verifies FS-001.3.2. Three.\n"
        "- **FS-001.6.4** Verifies FS-001.3.1. Four,\n  over two lines.\n"
    )
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("is returned.\n", "is returned.\n" + extra), encoding="utf-8")
    st.cmd_deprecate(repo, "FS-001.6.3", ["FS-001.6.4"])
    assert st.cmd_add(repo, "FS-001", 6, "Verifies FS-001.3.2. Five.") == "FS-001.6.5"
    lines = path.read_text(encoding="utf-8").splitlines()
    at = lines.index("- **FS-001.6.5** Verifies FS-001.3.2. Five.")
    assert (
        lines[at - 1].lstrip().startswith("> Deprecated by")
        and lines[at - 2] == "  over two lines."
    )
    assert st.check_all(repo) == []
    before = path.read_text(encoding="utf-8")
    with pytest.raises(st.ToolError, match="cites no requirement"):
        st.cmd_add(repo, "FS-001", 6, "No citation.")
    with pytest.raises(st.ToolError, match="section"):
        st.cmd_add(repo, "FS-001", 4, "x")
    with pytest.raises(st.ToolError, match="line break"):
        st.cmd_add(repo, "FS-001", 3, "a\nb")
    with pytest.raises(st.ToolError, match="does not exist"):
        st.cmd_add(repo, "FS-009", 3, "x")
    assert path.read_text(encoding="utf-8") == before
    assert st.main(["--root", str(repo), "add", "FS-001", "3", "It deletes the thing."]) == 0
    assert capsys.readouterr().out.strip() == "FS-001.3.3"


def test_deprecate_warns_when_a_requirement_loses_its_last_criterion(repo: Path) -> None:
    # FS-001.6.8
    old, newer = new(repo, "Old", "Newer")
    fill(old)
    fill(newer)
    text = old.read_text(encoding="utf-8")
    old.write_text(text.replace("FS-001.3.1 and FS-001.3.2.", "FS-001.3.1."), encoding="utf-8")
    warnings = st.cmd_deprecate(repo, "FS-002.6.1", ["FS-001.6.1"])
    assert any("requirement FS-001.3.1 now has no acceptance criterion" in w for w in warnings)
    assert not any("FS-001.3.2" in w for w in warnings)


def test_approve_sets_the_family_approved_or_changes_nothing(repo: Path) -> None:  # FS-001.6.2
    (parent,) = new(repo, "Parent")
    (child,) = new(repo, "Child", parent="FS-001")
    (grand,) = new(repo, "Grand", parent="FS-002")
    family = (parent, child, grand)
    for p in family:
        fill(p, status="draft")
    good = grand.read_text(encoding="utf-8")
    grand.write_text(good.replace("A stored thing", "TODO a stored thing"), encoding="utf-8")
    before = {p: p.read_text(encoding="utf-8") for p in family}
    with pytest.raises(st.ToolError, match="no TODO left"):
        st.cmd_approve(repo, "FS-001")
    assert all(p.read_text(encoding="utf-8") == t for p, t in before.items())
    grand.write_text(good, encoding="utf-8")
    assert st.cmd_approve(repo, "FS-001") == ["FS-001", "FS-002", "FS-003"]
    for p in family:
        text = p.read_text(encoding="utf-8")
        assert "x-fs-status: approved" in text and text.rstrip().endswith(": approved.")
    assert st.check_all(repo) == []
    with pytest.raises(st.ToolError, match="not draft"):
        st.cmd_approve(repo, "FS-001")


def test_approve_a_child_alone(repo: Path) -> None:  # FS-001.6.2
    (parent,) = new(repo, "Parent")
    (child,) = new(repo, "Child", parent="FS-001")
    fill(parent, status="draft")
    fill(child, status="draft")
    assert st.main(["--root", str(repo), "approve", "FS-002"]) == 0
    assert "x-fs-status: draft" in parent.read_text(encoding="utf-8")
    assert "x-fs-status: approved" in child.read_text(encoding="utf-8")


def test_claim_refuses_a_spec_that_is_not_approved(repo: Path) -> None:  # FS-001.6.3
    (path,) = new(repo, "Thing")
    fill(path, status="draft")
    with pytest.raises(st.ToolError, match="not approved"):
        st.cmd_claim(repo, "FS-001", ["app/x.py"])
    assert claim_refs(repo) == ""


def test_claims_on_implemented_specs_are_stale(repo: Path) -> None:  # FS-001.6.11
    x, y = new(repo, "X", "Y")
    fill(x)
    fill(y)
    st.cmd_claim(repo, "FS-001", ["app/main.py"])
    st.cmd_claim(repo, "FS-002", ["app/main.py"])
    assert "OVERLAP app/main.py: FS-001, FS-002" in st.cmd_claims(repo)
    x.write_text(
        x.read_text(encoding="utf-8").replace("x-fs-status: approved", "x-fs-status: implemented"),
        encoding="utf-8",
    )
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "ship x")
    git(repo, "push", "-q", "origin", "HEAD:main")
    seen = st.cmd_claims(repo)
    stale = [c for c in seen if c.startswith("STALE ")]
    assert len(stale) == 1 and stale[0].startswith("STALE FS-001 on ")
    assert not any(c.startswith("OVERLAP") for c in seen)


def test_ship_releases_the_family_claims(repo: Path) -> None:  # FS-001.6.5
    (parent,) = new(repo, "Parent")
    (child,) = new(repo, "Child", parent="FS-001")
    fill(parent)
    fill(child)
    st.cmd_claim(repo, "FS-001", ["a.py"])
    st.cmd_claim(repo, "FS-002", ["b.py"])
    assert claim_refs(repo)
    cover(repo, "FS-001.6.1", "FS-002.6.1")
    st.cmd_ship(repo, "FS-001")
    assert claim_refs(repo) == ""


def test_ship_without_claims_exits_0(repo: Path) -> None:  # FS-001.6.5
    (path,) = new(repo, "Thing")
    fill(path)
    cover(repo, "FS-001.6.1")
    assert st.main(["--root", str(repo), "ship", "FS-001"]) == 0


# ---------- FS-004 ----------

ABS = Path(st.__file__).resolve().as_posix()


def cover(root: Path, *ids: str) -> None:
    """An untracked test file that names the criteria, as coverage expects."""
    (root / "tests").mkdir(exist_ok=True)
    (root / "tests/test_cov.py").write_text("".join(f"# {i}\n" for i in ids), encoding="utf-8")


def branch(root: Path) -> str:
    res = subprocess.run(["git", "symbolic-ref", "--short", "HEAD"], cwd=root, capture_output=True)
    return res.stdout.decode().strip()


def new_log(root: Path, *titles: str) -> tuple[list[Path], list[str]]:
    prompt = root.parent / f"{root.name}-prompt.txt"
    prompt.write_text("Build it.\n", encoding="utf-8")
    out: list[str] = []
    return st.cmd_new(root, list(titles), prompt, "", log=out.append), out


def with_section_4(path: Path, files: str) -> None:
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("A table and an endpoint.", f"Edits {files}."), encoding="utf-8")


def test_new_leaves_the_default_branch(repo: Path) -> None:  # FS-004.6.1
    paths, out = new_log(repo, "First thing")
    assert branch(repo) == "feat/fs-001-first-thing"
    assert paths[0].exists()
    assert "switched to new branch feat/fs-001-first-thing" in out


def test_new_stops_when_its_branch_exists(repo: Path) -> None:  # FS-004.6.1
    (repo / "README.md").write_text("x\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "init")
    git(repo, "branch", "feat/fs-001-thing")
    with pytest.raises(st.ToolError, match="feat/fs-001-thing already exists; FS-001"):
        new(repo, "Thing")
    assert not (repo / "docs").exists()
    assert branch(repo) == "main"


def test_new_announces_each_reservation(repo: Path) -> None:  # FS-004.6.2
    _, out = new_log(repo, "One", "Two")
    refs = subprocess.run(
        ["git", "ls-remote", "origin", "refs/feature-specs/*"],
        cwd=repo, capture_output=True, text=True, check=True,
    ).stdout  # fmt: skip
    for sid in ("FS-001", "FS-002"):
        assert f"reserved {sid} at refs/feature-specs/{sid} on origin" in out
        assert f"refs/feature-specs/{sid}" in refs


def test_new_lists_every_file_it_changes(repo: Path) -> None:  # FS-004.6.3
    _, out = new_log(repo, "Thing")
    for rel in (
        "docs/features/FS-001-thing.md",
        "docs/features/prompts/FS-001.md",
        "docs/features/index.md",
        "docs/features/prompts/index.md",
    ):
        assert rel in out
    assert any(line.startswith(".gitattributes (") and "union merge" in line for line in out)
    assert any(line.startswith("docs/index.md (") for line in out)
    _, out = new_log(repo, "Other")
    assert not any(line.startswith((".gitattributes", "docs/index.md")) for line in out)


@pytest.mark.parametrize(
    ("name", "text", "advice"),
    [
        (".pymarkdown.json", "{}", "extensions.front-matter.enabled"),
        ("pyproject.toml", "[tool.pymarkdown]\n", "extensions.front-matter.enabled"),
        (".markdownlint.json", "{}", "front_matter_title"),
    ],
)
def test_new_warns_about_markdown_linters(repo: Path, name: str, text: str, advice: str) -> None:
    # FS-004.6.15
    (repo / name).write_text(text, encoding="utf-8")
    _, out = new_log(repo, "Thing")
    warnings = [line for line in out if line.startswith("warning:")]
    assert len(warnings) == 1 and name in warnings[0] and advice in warnings[0]


def test_new_without_a_linter_config_does_not_warn(repo: Path) -> None:  # FS-004.6.15
    (repo / "pyproject.toml").write_text("[tool.ruff]\n", encoding="utf-8")
    (repo / ".markdownlintignore").write_text("vendor/\n", encoding="utf-8")
    (repo / ".markdownlint.json").write_text(
        '{"MD025": {"front_matter_title": ""}}', encoding="utf-8"
    )  # already allows front matter
    _, out = new_log(repo, "Thing")
    assert not any(line.startswith("warning:") for line in out)


def test_check_reindex_accepts_a_new_description(repo: Path) -> None:  # FS-004.6.16
    (path,) = new(repo, "Thing")
    fill(path)
    (repo / "docs/index.md").unlink()  # deleted on purpose; the hook must not bring it back
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("Does it.", "Does more."), encoding="utf-8")
    assert st.cmd_check(repo, [str(path)], None)  # without --reindex the index is stale
    assert st.main(["--root", str(repo), "check", "--reindex", str(path)]) == 0
    assert "Does more." in (repo / "docs/features/index.md").read_text(encoding="utf-8")
    assert not (repo / "docs/index.md").exists()
    hooks = (SRC / "feature-spec/hooks.yaml").read_text(encoding="utf-8")
    assert "spec_tool.py check --reindex" in hooks


def test_claim_prints_what_it_recorded(repo: Path, capsys) -> None:  # FS-004.6.6
    (path,) = new(repo, "Thing")
    fill(path)
    with_section_4(path, "`app/main.py`")
    assert st.main(["--root", str(repo), "claim", "FS-001", "--files", "app/main.py"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        f"claimed FS-001 on {branch(repo)} at refs/feature-specs/claims/FS-001: app/main.py"
    ]


def test_design_reads_the_recorded_setting(tmp_path: Path) -> None:  # FS-004.6.7
    root = tmp_path / "web-api"
    (root / "docs/features").mkdir(parents=True)
    (tmp_path / "web-design").mkdir()
    assert st.cmd_design(root).startswith(f"design: {tmp_path / 'web-design'}\n")
    config = root / "docs/features/spec-tool.json"
    config.write_text('{"design": "none"}', encoding="utf-8")
    assert st.cmd_design(root) == "design: none (recorded in docs/features/spec-tool.json)"
    (tmp_path / "acme-design").mkdir()
    config.write_text('{"design": "../acme-design"}', encoding="utf-8")
    assert st.cmd_design(root).startswith(f"design: {(tmp_path / 'acme-design').resolve()}\n")
    config.write_text('{"design": "../missing"}', encoding="utf-8")
    with pytest.raises(st.ToolError, match="missing"):
        st.cmd_design(root)


def test_index_lists_other_spec_folders(repo: Path) -> None:  # FS-004.6.8
    new(repo, "Thing")
    (repo / "specs/old").mkdir(parents=True)
    (repo / "specs/routing.md").write_text("Intro.\n# Routing plan\n", encoding="utf-8")
    (repo / "specs/old/plan.md").write_text("# Old plan\n", encoding="utf-8")
    out = st.cmd_index(repo)
    assert "Other spec folders:" not in out and '"spec_dirs"' in out and "specs/" in out
    (repo / "docs/features/spec-tool.json").write_text('{"spec_dirs": ["specs"]}', encoding="utf-8")
    out = st.cmd_index(repo)
    assert "Other spec folders:" in out
    assert "  specs/routing.md Routing plan" in out and "  specs/old/plan.md Old plan" in out
    assert '"spec_dirs"' not in out


def test_plan_prompts_name_the_tool_st_and_give_the_path_once(repo: Path) -> None:
    # FS-004.6.9
    (path,) = new(repo, "Thing")
    fill(path)
    out = st.cmd_plan(repo, "FS-001")
    for cmd in (
        "claims",
        "claim FS-001",
        "release FS-001",
        "check",
        "coverage FS-001",
        "ship FS-001",
    ):
        assert f"`ST {cmd}" in out
    assert out.count(ABS) == 1
    assert (
        "ST is `python <feature-spec plugin>/scripts/spec_tool.py`. "
        f'Where this prompt was printed: `python "{ABS}"`.'
    ) in out
    assert "FS-NNN.6.1" in out  # the test-naming convention


def test_coverage_lists_criteria_without_a_test(repo: Path, capsys) -> None:
    # FS-004.6.17, FS-004.6.19
    (path,) = new(repo, "Thing")
    fill(path)
    text = path.read_text(encoding="utf-8").replace(
        "- **FS-001.6.1** Verifies FS-001.3.1 and FS-001.3.2. A stored thing is returned.\n",
        "- **FS-001.6.1** Verifies FS-001.3.1. One.\n"
        "- **FS-001.6.2** Verifies FS-001.3.2. Two.\n"
        "- **FS-001.6.3** Verifies FS-001.3.1. A manual check: three.\n"
        "- **FS-001.6.10** Verifies FS-001.3.2. Ten.\n",
    )
    path.write_text(text, encoding="utf-8")
    (repo / "tests").mkdir()
    # fixture IDs are built, so no comment in this file names a real criterion
    one, two, ten = (f"FS-001.6.{n}" for n in (1, 2, 10))
    (repo / "tests/test_a.py").write_text(f"# {one}\n# {ten}\n", encoding="utf-8")
    git(repo, "add", "tests/test_a.py")
    (repo / "CHANGELOG.md").write_text("Fixes FS-001.6.2.\n", encoding="utf-8")
    assert st.cmd_coverage(repo, "FS-001") == (["FS-001.6.2"], ["FS-001.6.3"])
    assert st.main(["--root", str(repo), "coverage", "FS-001"]) == 1
    out = capsys.readouterr().out
    assert "missing FS-001.6.2" in out and "manual FS-001.6.3" in out
    (repo / "src").mkdir()
    (repo / "src/latest_api.py").write_text(f"# {two}\n", encoding="utf-8")  # not a test
    assert st.main(["--root", str(repo), "coverage", "FS-001"]) == 1
    (repo / "tests/test_c.py").write_text(f'ID = "{two}"\n', encoding="utf-8")  # no comment
    assert st.main(["--root", str(repo), "coverage", "FS-001"]) == 1
    (repo / "src/App.spec.tsx").write_text(f"// {two}\n", encoding="utf-8")  # untracked
    assert st.main(["--root", str(repo), "coverage", "FS-001"]) == 0


def test_claims_and_plan_follow_a_default_branch_other_than_main(repo: Path) -> None:
    # FS-001.6.11
    x, y = new(repo, "X", "Y")
    fill(x)
    fill(y)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "specs")
    git(repo, "push", "-q", "origin", "HEAD:master")
    git(repo, "fetch", "-q", "origin")
    git(repo, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/master")
    assert "WARNING" not in st.cmd_plan(repo, "FS-001")
    st.cmd_claim(repo, "FS-001", ["app/main.py"])
    st.cmd_claim(repo, "FS-002", ["app/main.py"])
    x.write_text(
        x.read_text(encoding="utf-8").replace("x-fs-status: approved", "x-fs-status: implemented"),
        encoding="utf-8",
    )
    git(repo, "commit", "-qam", "ship x")
    git(repo, "push", "-q", "origin", "HEAD:master")
    seen = st.cmd_claims(repo)
    stale = [c for c in seen if c.startswith("STALE ")]
    assert len(stale) == 1 and stale[0].startswith("STALE FS-001 on ")
    assert not any(c.startswith("OVERLAP") for c in seen)


def test_settings_with_wrong_value_types_are_refused(repo: Path) -> None:  # FS-004.6.18
    new(repo, "Thing")
    config = repo / "docs/features/spec-tool.json"
    config.write_text('{"design": true}', encoding="utf-8")
    with pytest.raises(st.ToolError, match='"design" must be a string'):
        st.cmd_design(repo)
    config.write_text('{"spec_dirs": "specs"}', encoding="utf-8")
    with pytest.raises(st.ToolError, match='"spec_dirs" must be a list of folder names'):
        st.cmd_index(repo)


def test_ship_refuses_until_every_criterion_has_a_test(repo: Path) -> None:  # FS-004.6.11
    (path,) = new(repo, "Thing")
    fill(path)
    st.cmd_claim(repo, "FS-001", ["app/x.py"])
    before = path.read_text(encoding="utf-8")
    with pytest.raises(st.ToolError, match="FS-001.6.1"):
        st.cmd_ship(repo, "FS-001")
    assert path.read_text(encoding="utf-8") == before
    assert "refs/feature-specs/claims/FS-001" in claim_refs(repo)
    cover(repo, "FS-001.6.1")
    assert st.cmd_ship(repo, "FS-001") == ["FS-001"]


def test_claim_warns_when_files_differ_from_section_4(repo: Path) -> None:  # FS-004.6.12
    (path,) = new(repo, "Thing")
    fill(path)
    with_section_4(path, "`app/main.py`")
    out = st.cmd_claim(repo, "FS-001", ["tests/test_x.py"])
    assert "warning: claimed but not in section 4: tests/test_x.py" in out
    assert "warning: in section 4 but not claimed: app/main.py" in out
    assert "refs/feature-specs/claims/FS-001" in claim_refs(repo)


def test_amend_replaces_an_item_of_an_implemented_spec(repo: Path) -> None:  # FS-004.6.13
    (path,) = new(repo, "Thing")
    fill(path)
    cover(repo, "FS-001.6.1")
    st.cmd_ship(repo, "FS-001")
    out = st.cmd_amend(repo, "FS-001.3.2", "The service returns the thing in 1 s.", "defect")
    assert out[0] == "FS-001.3.3"
    text = path.read_text(encoding="utf-8")
    assert "> Deprecated by [FS-001.3.3]" in text
    assert text.rstrip().endswith(": FS-001.3.2 replaced by FS-001.3.3: defect.")
    assert any("requirement FS-001.3.3 has no acceptance criterion" in line for line in out)
    for bad in ("FS-001.3.9", "FS-001.3.2"):  # missing; already deprecated after the add
        with pytest.raises(st.ToolError):
            st.cmd_amend(repo, bad, "x", "y")
        assert path.read_text(encoding="utf-8") == text


def test_new_reads_the_prompt_from_stdin(repo: Path, monkeypatch) -> None:  # FS-004.6.14
    import io

    prompt = "Build it, with ünïcode.\n"
    stdin = io.TextIOWrapper(io.BytesIO(prompt.encode("utf-8")), encoding="utf-8")
    monkeypatch.setattr(sys, "stdin", stdin)
    assert st.main(["--root", str(repo), "new", "--title", "T", "--prompt-file", "-"]) == 0
    log = (repo / "docs/features/prompts/FS-001.md").read_text(encoding="utf-8")
    assert prompt.rstrip() in log


def test_approve_and_ship_change_a_quoted_status(repo: Path) -> None:
    (path,) = new(repo, "Thing")
    fill(path, status='"draft"')
    st.cmd_approve(repo, "FS-001")
    assert st.load_specs(repo)[0]["FS-001"].meta["x-fs-status"] == "approved"
    path.write_text(path.read_text(encoding="utf-8").replace(
        "x-fs-status: approved", "x-fs-status: 'approved'"), encoding="utf-8")  # fmt: skip
    (repo / "tests").mkdir()
    (repo / "tests/test_x.py").write_text("# FS-001.6.1\n", encoding="utf-8")
    st.cmd_ship(repo, "FS-001")
    assert st.load_specs(repo)[0]["FS-001"].meta["x-fs-status"] == "implemented"


def test_a_stray_fs_file_is_reported_not_a_crash(repo: Path) -> None:
    (path,) = new(repo, "Thing")
    fill(path)
    (repo / "docs/features/FS-notes.md").write_text("# notes\n", encoding="utf-8")
    assert st.cmd_check(repo, [str(path)], None, reindex=True) == []
    assert any(p.startswith("docs/features/FS-notes.md: x-fs-id") for p in st.check_all(repo))
    assert "FS-001" in st.cmd_index(repo)


def test_deprecate_writes_nothing_when_one_item_is_missing(repo: Path) -> None:
    a, b = new(repo, "A", "B")
    fill(a)
    fill(b)
    before = a.read_text(encoding="utf-8")
    with pytest.raises(st.ToolError, match="FS-001.3.9 does not exist"):
        st.cmd_deprecate(repo, "FS-002.3.1", ["FS-001.3.1", "FS-001.3.9"])
    assert a.read_text(encoding="utf-8") == before
    st.cmd_deprecate(repo, "FS-002.3.1", ["FS-001.3.1", "FS-001.3.1"])
    assert a.read_text(encoding="utf-8").count("Deprecated by") == 1


def test_a_two_part_item_id_is_reported_and_add_skips_it(repo: Path) -> None:
    (path,) = new(repo, "Thing")
    fill(path)
    path.write_text(path.read_text(encoding="utf-8").replace(
        "- **FS-001.3.2**", "- **FS-001.3**"), encoding="utf-8")  # fmt: skip
    assert any("item FS-001.3 needs the form FS-001.3.<n>" in p for p in st.check_all(repo))
    assert st.cmd_add(repo, "FS-001", 3, "New requirement.") == "FS-001.3.2"


def test_a_parent_loop_is_reported_and_plan_refuses(repo: Path) -> None:
    a, b = new(repo, "A", "B")
    fill(a)
    fill(b)
    for p, parent in ((a, "FS-002"), (b, "FS-001")):
        p.write_text(p.read_text(encoding="utf-8").replace(
            'x-fs-parent: ""', f'x-fs-parent: "{parent}"'), encoding="utf-8")  # fmt: skip
    assert any("x-fs-parent forms a loop" in p for p in st.check_all(repo))
    with pytest.raises(st.ToolError, match="forms a loop"):
        st.cmd_plan(repo, "FS-001")


def test_a_multiline_description_matches_its_index_line(repo: Path) -> None:
    (path,) = new(repo, "Thing")
    fill(path)
    path.write_text(path.read_text(encoding="utf-8").replace(
        'description: "Does it."', 'description: "Does\\nit."'), encoding="utf-8")  # fmt: skip
    st.cmd_reindex(repo)
    assert st.check_all(repo) == []


def test_percent_encoded_link_and_placeholder_in_title(repo: Path) -> None:
    (path,) = new(repo, "Support {repo} names")
    assert "# FS-001 Support {repo} names" in path.read_text(encoding="utf-8")
    fill(path)
    (repo / "docs/features/my file.md").write_text("x", encoding="utf-8")
    path.write_text(path.read_text(encoding="utf-8").replace(
        "Customers need it.", "See [f](my%20file.md)."), encoding="utf-8")  # fmt: skip
    assert st.check_all(repo) == []


def test_every_plan_prompt_points_to_the_wave_completion_choices(repo: Path) -> None:
    # FS-008.6.6
    (parent,) = new(repo, "Parent")
    first, second = new(repo, "First", "Second", parent="FS-001")
    (leaf,) = new(repo, "Leaf")
    for p, deps in ((parent, "[]"), (first, "[]"), (second, "[FS-002]"), (leaf, "[]")):
        fill(p, depends=deps)
    text = parent.read_text(encoding="utf-8").replace(
        "- **FS-001.3.1** The service stores the thing.\n"
        "- **FS-001.3.2** The service returns the thing.\n",
        "Held by the child specs.\n",
    )
    parent.write_text(
        text.replace("Verifies FS-001.3.1 and FS-001.3.2.", "Verifies FS-002.3.1."),
        encoding="utf-8",
    )
    assert st.check_all(repo) == []
    family, alone = st.cmd_plan(repo, "FS-001"), st.cmd_plan(repo, "FS-004")
    assert "## Wave 2" in family and "## Integration" in family
    prompts = [b.split("```")[0] for out in (family, alone) for b in out.split("```text")[1:]]
    assert len(prompts) == 4  # two waves, the integration prompt, and the leaf
    for prompt in prompts:
        for needle in ("`Verify`", "`Review`", "`Next wave`", "`Ship`", "`plan-spec`"):
            assert needle in prompt
        assert prompt.count(ABS) == 1
