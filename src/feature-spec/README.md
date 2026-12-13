# feature-spec user guide

`feature-spec` helps you and a coding agent go from a one-line feature request to shipped, tested code. The agent writes a specification, you review and approve it, the agent plans and builds it in waves, and every acceptance criterion ends up with a test. This guide is for the person driving the agent. The agent follows the skills in [`skills/write-spec`](skills/write-spec/SKILL.md) and [`skills/plan-spec`](skills/plan-spec/SKILL.md).

In this guide, `ST` means `python <feature-spec plugin>/scripts/spec_tool.py`. You rarely type it: the agent runs it and shows you what it printed.

## Install

**Claude Code:**

```text
/plugin marketplace add agentic-ai-tools/agentic-ai-tools-plugins
/plugin install feature-spec@agentic-ai-tools
```

**Cursor:** add `https://github.com/agentic-ai-tools/agentic-ai-tools-plugins` as a plugin marketplace in Cursor's settings, then install `feature-spec`.

You need Python 3 and `git`, and the repository needs an `origin` remote you can push to. To enable the plugin for everyone who opens a repository, see the [root README](../../README.md).

## How it works

- **A spec lives with the code.** Each spec is a Markdown file, `docs/features/FS-NNN-<slug>.md`, in the repository that builds the feature. It covers work in that one repository only.
- **IDs never collide.** `ST new` reserves the next `FS-NNN` by pushing a ref under `refs/feature-specs/` to `origin`, so two people or agents on different machines never get the same number.
- **Every item has an ID you can cite.** Requirements are `FS-NNN.3.n` and acceptance criteria are `FS-NNN.6.n`. A test names the criterion it verifies in a comment, such as `# FS-012.6.1`, and `ST coverage` uses that to show which criteria have no test yet. A criterion that says "A manual check" is checked by a person.
- **Statuses.** `draft` while it is written, `approved` once you approve it, `implemented` once it ships, and `superseded` when every item has been replaced.
- **Big specs split.** A large spec becomes a parent with child specs. Children that do not depend on each other form a wave and can be built in parallel. `ST plan` prints one plan-mode prompt per child, wave by wave.
- **Claims.** Before writing code, an agent claims its spec on `origin` with the files it will edit. Other agents see the claim with `ST claims`, and are warned when two claims name the same file.
- **The edit hook.** Each time the agent edits a spec, the plugin checks it and updates the indexes. It runs only the local checker, makes no network call, and reads no secret.

## Single-repository flow

Most features change one repository. *You* and *Agent* mark who acts.

1. *You:* ask for a spec, for example "write a spec for exporting cases as CSV". The agent starts the `write-spec` skill.
2. *Agent:* runs `ST new`. It reserves `FS-NNN` on `origin`, switches to a branch `feat/fs-NNN-<slug>` if you are on the default branch, and creates the spec, its prompt log, and the index entries. It shows you every ref, branch, and file it touched.
3. *Agent:* finds context with `ST design` (the design repository and any contracts repository next to this one), reads the existing specs with `ST index`, and asks you anything that would change the spec's shape. *You:* answer.
4. *Agent:* drafts every section, splits a large spec into children, runs a consistency review against the existing specs, and fixes everything `ST check` reports.
5. *Agent:* opens `docs/features/index.md` and the spec in your editor and asks **Approve** or **Request changes**. *You:* read it. Request changes with what to change, and the agent edits, reviews, checks, and asks again.
6. *Agent:* on **Approve**, runs `ST approve`, then asks **Plan now**, **Show plan prompts**, or **Later**.
7. *Agent:* on **Plan now**, enters plan mode with the first wave's prompt (it asks which spec when a wave has several). Where it cannot switch modes, it shows the prompt for you to paste into plan mode (Shift+Tab or `/plan` in Claude Code, Plan mode in Cursor). *You:* approve the plan.
8. *Agent:* runs `ST claims` and `ST claim`, then builds test-first: each step writes a failing test, then the code.
9. *Agent:* when the build is done, asks **Verify** (run the tests and `ST coverage`), **Review** (run an installed code-review skill such as `ponytail-review`), or **Next wave**.
10. *You:* choose **Next wave** to plan the next wave's specs, which goes back to step 7. The agent first warns if another spec in the same wave is still claimed.
11. *Agent:* after the last wave (or the parent's integration work), **Ship** replaces Next wave. It runs `ST coverage` and then `ST ship`, which marks the specs `implemented`. *You:* open the pull request and merge it. The agent runs `ST release` for any claim still open.

```mermaid
flowchart TD
    A["You: ask for a spec"] --> B["Agent: ST new reserves FS-NNN, creates branch and files"]
    B --> C["Agent: gathers context, asks questions"]
    C --> D["Agent: drafts, reviews, ST check"]
    D --> E{"You: Approve or Request changes?"}
    E -- "Request changes" --> D
    E -- "Approve" --> F["Agent: ST approve"]
    F --> G{"Plan now, Show plan prompts, or Later?"}
    G -- "Later" --> L["Resume later with plan-spec"]
    G -- "Plan now" --> H["Plan mode: you approve the plan"]
    H --> I["Agent: ST claim, builds test-first"]
    I --> J{"Verify, Review, or Next wave / Ship?"}
    J -- "Verify or Review" --> J
    J -- "Next wave" --> H
    J -- "Ship" --> K["Agent: ST coverage, ST ship"]
    K --> M["You: open and merge the pull request"]
```

## Multi-repository flow

A feature that touches several repositories gets one spec per repository. This example uses four sibling repositories: `acme-design` holds the requirements and decision records (ADRs), `acme-contracts` holds the shared API contracts, and `acme-api` and `acme-web` build the feature.

1. *You:* make the design change first in `acme-design`: a requirement, an ADR, or both, merged through its own pull request. If one prompt would edit more than one repository, `write-spec` stops and asks for this step.
2. *Agent, in `acme-contracts`:* writes, builds, and ships a spec for the contract change, then the contracts repository publishes a release such as `v1.4.0`.
3. *Agent, in `acme-api`:* writes a spec for the API's part. Section 1 cites design files as code, such as `` `acme-design:products/export.md` ``, `x-fs-requirement` names the requirement or ADR it serves, and `x-fs-depends-on` pins the contracts release in the form `<repo>@<version>`, here `acme-contracts@v1.4.0`.
4. *Agent, in `acme-web`:* does the same for the web app's part. The two specs are independent and can be built in parallel.
5. *Agent:* `ST plan` in each repository lists `acme-contracts@v1.4.0` as an external prerequisite. *You:* confirm it is released before wave 1 starts.
6. Each implementing repository then follows the single-repository flow from step 5 on.

```mermaid
flowchart LR
    subgraph design["acme-design"]
        R["Requirement or ADR merged"]
    end
    subgraph contracts["acme-contracts"]
        C1["Spec, build, ship"] --> C2["Release v1.4.0"]
    end
    subgraph api["acme-api"]
        A1["Spec: depends on acme-contracts@v1.4.0"] --> A2["Plan, build, ship"]
    end
    subgraph web["acme-web"]
        W1["Spec: depends on acme-contracts@v1.4.0"] --> W2["Plan, build, ship"]
    end
    R --> C1
    R --> A1
    R --> W1
    C2 --> A2
    C2 --> W2
```

## Workspace layout

Agents work best when every repository of a product is checked out side by side under one parent folder:

```text
code/
├── acme-design/
├── acme-contracts/
├── acme-api/
├── acme-api-fs-012/
└── acme-web/
```

- **Names.** `ST design` finds the design repository as a sibling named `<prefix>-design` and the contracts repository as `<prefix>-contracts`, where the prefix is the start of the current repository's name (`acme` for `acme-api`). It also finds any repository whose name `AGENTS.md` writes as code, such as `` `acme-design` ``.
- **Design elsewhere, or none.** If the design repository is somewhere else, or there is none, record it once in `docs/features/spec-tool.json`, committed with the specs: `{"design": "../planning"}` or `{"design": "none"}`. Paths are relative to the repository root.
- **Worktrees.** For a parallel session, put the worktree in the same parent folder, named after the repository plus `-` and a suffix, like `acme-api-fs-012` above. Plan prompts refer to other repositories as `../<repo>`, which then still resolves, and `ST design` still finds `acme-design`. A worktree inside the repository, such as under `.claude/worktrees/`, breaks those paths. From a worktree, `ST design` prints no role lines, because the design repository mentions `acme-api`, not the worktree's name.
- **One session per repository.** Start each agent session at the root of the repository it changes. Give it read access to the siblings: in Claude Code with `claude --add-dir ../acme-design --add-dir ../acme-contracts`, or once with `permissions.additionalDirectories` in the repository's `.claude/settings.json`; in Cursor, open a multi-root workspace with the repository and its siblings.

## Commands

The agent runs these as `ST <command>` from the repository root. Add `--help` to any of them for its options.

| Command | What it does |
| --- | --- |
| `new` | Reserves the next `FS-NNN` on `origin`, creates the spec and its prompt log, and updates the indexes. |
| `design` | Prints the design repository, other context repositories such as contracts, and the lines that describe this repository's role. |
| `reindex` | Rewrites `docs/features/index.md` and the prompt log index from the specs. |
| `index` | Lists every spec with its active items, and the files in any other spec folders. |
| `check` | Checks specs for format, IDs, references, and status rules. `--reindex` updates the indexes first, `--base <ref>` also reports items changed or removed since that ref. |
| `deprecate` | Marks older items as replaced by a new one. |
| `add` | Appends the next requirement or acceptance criterion to a spec. |
| `amend` | Replaces an item of a merged spec with a new one, deprecates the old one, and writes the changelog line. |
| `approve` | Sets a spec and its children to `approved`, or changes nothing and lists what to fix. |
| `plan` | Prints the plan-mode prompts, wave by wave, and warns about shared files and external prerequisites. |
| `coverage` | Lists the acceptance criteria that no test names, and the manual checks. |
| `ship` | Sets a spec and its children to `implemented` and releases their claims. Refuses while a criterion has no test. |
| `claim` | Records on `origin` that you are building a spec, with the files you will edit. |
| `claims` | Lists every claim, marks `OVERLAP` when two claims name a file and `STALE` when the spec has shipped. |
| `release` | Removes a claim. |

## Troubleshooting

- **`new` fails because it cannot reach `origin`.** IDs are reserved on `origin`, so `new` needs a remote named `origin` that you can push to and a working connection. Add the remote or reconnect, then run it again. The agent never makes up an ID.
- **`design` prints `design: none`.** No sibling folder matches. Check the [workspace layout](#workspace-layout), or record the answer in `docs/features/spec-tool.json` so the agent stops asking.
- **`plan` warns that the spec files differ from `origin/main`.** The specs are on your branch but not merged yet. Planning in the same session on that branch works. A session started from `main` would not find them, so merge the spec pull request first, or start the session on the branch.
- **`claim` refuses.** The spec is not `approved` yet, or another agent already claims it. Approve it, or agree with the other session who builds it.
- **`ship` refuses.** `coverage` reports an acceptance criterion that no test names. Add the test with `# FS-NNN.6.n` in a comment on or above it, then run `ship` again.
- **Specs are not checked after an edit.** The edit hook needs Python 3. In Cursor it runs `python`, so on macOS put a `python` on `PATH`, for example Homebrew's `$(brew --prefix python)/libexec/bin`. Until then, ask the agent to run `ST check --reindex` after each edit.
