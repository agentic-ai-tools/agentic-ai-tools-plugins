---
name: write-spec
description: Write a feature specification from a prompt, stored with the repository that implements it as an OKF concept in docs/features/ with citable item IDs, context from the matching design and contracts repositories, questions to the user for anything missing, a consistency review, and decomposition into child specs when it is too large to plan at once. Use when asked to write, draft, or spec a feature.
---

# Write a feature specification

The user's prompt is the argument given with this skill. If there is none, ask for it.

`ST` below means `python <plugin>/scripts/spec_tool.py`, that is, `python <this skill's folder>/../../scripts/spec_tool.py`. Resolve that to an absolute path once, from the skill's base directory, and run every command with it. Write the path into any handoff note or memory, because a context summary drops the base directory. Run every command from the root of the repository the feature is built in. A spec only covers work done in that repository.

Scripts do everything that is deterministic. Do not hand-edit IDs, index files, or deprecation markers. The plugin's edit hook runs `ST check --reindex` on each edited spec, so the indexes follow the frontmatter. If the hook did not run, because the plugin is not installed, run `ST check --reindex` yourself after each edit.

Optional repository settings live in `docs/features/spec-tool.json`, committed with the specs: `"design"` is `"none"` or a path to the design repository relative to the repository root, and `"spec_dirs"` lists folders of older specs, for example `{"design": "none", "spec_dirs": ["specs"]}`. Never put an absolute path or a credential in it.

## Steps

0. **Stop for a design change.** Before `ST new`, decide whether the prompt would edit files in more than one repository, or would change a contract that other repositories consume. Adopting a release another repository has already published is not such a change. If it is, stop and tell the user that this is a design change to make in the design repository first (ADRs, product requirements, architecture). Continue, with this repository's part only, once the user confirms that the design change is merged or that the work is limited to this repository.
1. **Log the prompt.** If the prompt contains a secret or a credential, stop and ask the user to remove it, because the prompt log is committed. Otherwise, pick a short title and run `ST new --title "<title>" --prompt-file -` with the prompt verbatim on standard input, or `--prompt-file <file>`. This reserves the next `FS-NNN` on `origin`, creates the spec from the template and the prompt log, and updates the indexes. On the default branch it first creates and switches to `feat/fs-NNN-<slug>`. Show the user what it prints: the ref it pushed, the branch, every file it created or changed, and any warning that the repository's markdown linter needs front matter enabled. If it fails because the repository is offline or has no origin, tell the user. Never make up an ID.
2. **Find the context.** Run `ST design`. It prints the design repository, a `context:` line for each other sibling repository it found (contracts, for example), and `role:` lines. If it prints `design: none` without `(recorded in ...)`, ask the user where the design or planning repository is, or whether there is one, and record the answer as `"design"` in `docs/features/spec-tool.json`, so the next spec does not ask again. Add any other repository the prompt names.
3. **Gather context.** Hand the prompt, the design path, every context path, the repository name, and the `role:` lines to the `spec-context` agent. Use what it returns, and do not read those repositories yourself unless it reports a gap.
4. **Read the existing specs.** Run `ST index`. Open an existing spec only when an item in the index bears on this one. It also lists the files under `Other spec folders:`; read those whose heading bears on this spec. If it says that `specs/` holds documents the tool does not read, ask the user whether they are specs, and if so add the folder to `"spec_dirs"`.
5. **Ask blocking questions first.** If a gap or conflict from step 3 would change the structure of the spec, or every child of it (who owns a data store, which contract version to pin, a requirement the design contradicts), ask the user now, before drafting. Up to four at a time, with AskUserQuestion where it exists.
6. **Draft.** Fill in every section of the spec file. Keep the headings exactly as they are.
   - Section 1 cites design and contract files as code, `` `<repo>:path/file.ext` ``, and never as links. Any file type is fine, for example `` `acme-contracts:openapi/api.yaml` ``. Put the requirement or decision ID the spec serves in `x-fs-requirement`.
   - Section 4 names, as code, every file the work edits, as a path from the repository root, for example `` `app/main.py` `` or `` `./pyproject.toml` ``. `plan` uses these names to warn when parallel specs touch the same file.
   - Each requirement is one testable statement: `- **FS-NNN.3.n** ...`. Each acceptance criterion names the requirements it verifies: `- **FS-NNN.6.n** Verifies FS-NNN.3.1. ...`.
   - Add an item to an existing spec with `ST add FS-NNN <3 or 6> "<text>"`. It picks the next number and puts the item on its own line.
   - Never cite a spec ID from another repository: IDs are per repository. Cite the design or contract file as `` `<repo>:path` `` instead.
   - Write "the contracts release this spec depends on", never the version number. The version goes only in `x-fs-depends-on`, so moving to a new release changes one line and deprecates nothing. `ST check` reports a version in a draft item.
   - Number new items after the highest number used so far. Never renumber an item. A draft item's text may be rewritten until the spec first merges to `main`. After that, an item that is wrong or no longer wanted gets deprecated (step 9).
   - Work that belongs to another repository goes under Out of scope as "spec in `<repository>`".
   - A prerequisite released by another repository goes in `x-fs-depends-on` as `<repo>@<version>`, for example `acme-contracts@v0.1.0`.
   - Set `description` to one sentence. The edit hook updates the index.
7. **Split it if it is too big.** Split when there are more than about 8 requirements, more than one deployable component, or parts that could be built in parallel. Run `ST new --parent FS-NNN --title "<child 1>" --title "<child 2>" ...` with no `--prompt-file`: children link to the parent's prompt log. Give a child its own `--prompt-file` only when a later prompt changes it.
   - The parent keeps sections 1 and 2 and the feature-level acceptance criteria. It may hold no requirements of its own. Its criteria verify the children's requirements (`Verifies FS-002.3.1 ...`), and must not repeat a criterion a child already has.
   - Each child gets its own requirements and sets `x-fs-depends-on` on any sibling it needs first, so that independent children can be planned in parallel. List the children in the parent's section 7.
8. **Self-check, then ask.** For each acceptance criterion, check that every route, file, or behaviour it uses exists by its wave in section 7. A criterion that needs a later sibling belongs to the parent or to that sibling. Then write each missing or ambiguous point under Open questions. Ask the user, fold each answer into the spec, and remove the question. Repeat until the section reads exactly `None.`
9. **Review for consistency.** Give the spec paths (the parent and every child) and the output of `ST index` to the `spec-reviewer` agent.
   - `CONTRADICTS <new> <old>`: an older spec outside this set. Show the user both items. If they agree, run `ST deprecate <new item> <old item>` and say why in section 9. If it warns that a requirement now has no acceptance criterion, deprecate that requirement too, or add a criterion, before you go on. A replacement inside the same spec works the same way: add the new item with the next number, then deprecate the old one.
   - `INCONSISTENT` and `CONTRACT`: fix the draft in place. Never deprecate for these.
   - `OVERLAPS`: cite the other item. If a parent's criterion repeats a child's, remove it from the parent.
   - `AMBIGUOUS` and `UNTESTABLE`: handle as in step 8.
10. **Check.** Run `ST check` and fix every line it prints until it exits 0. After a pull request, `ST check --base origin/main` also reports items deleted since `main`.
11. **Review with the user.** Only after step 9 has run, section 8 of every spec in the family reads `None.`, and `ST check` exits 0:
    - Open `docs/features/index.md` and the top spec of the family (the parent when it has children) in the user's editor. Use the agent's open-file tool if it has one. Otherwise, when the environment variable `TERM_PROGRAM` is `vscode`, run `cursor -r "<file>" ...` in Cursor or `code -r "<file>" ...` elsewhere, if that command is on `PATH`. Always also print both files as a Markdown link relative to the repository root, for example `[index](docs/features/index.md)`.
    - Ask one question that names the spec IDs and titles, with exactly the choices `Approve` and `Request changes`. Use AskUserQuestion, or the agent's own multiple-choice question tool, where it exists. Otherwise ask in text with those two words as the replies. A free-text answer, such as the tool's "Other", is `Request changes` with that text as the change.
    - On `Request changes`, ask what to change unless the answer already says it. Edit the specs, repeat steps 8 to 10, and then ask again. Never approve on this path.
12. **Approve.** On `Approve`, or when the user says to approve, run `ST approve <top ID>` and show its output. It approves the spec and all its children, with a changelog line in each, or changes nothing and lists what to fix (a TODO left, open questions, a version in an item). When it refuses, show the reasons and continue as on `Request changes`. Never edit the status by hand. When it succeeds, ask one question in the same way, with the choices `Plan now`, `Show plan prompts`, and `Later`, and follow a free-text answer as an instruction. Handle the answer as the `plan-spec` skill's **After approval** section says.
13. **Ship.** Each test names the acceptance criterion it verifies in a comment, such as `# FS-NNN.6.1` or `// FS-NNN.6.1`. An ID in a string, such as test data, does not count. In the last pull request that implements the spec, before it merges, run `ST coverage FS-NNN`; it lists each criterion that no test file names. A criterion that says "A manual check" is listed as manual and does not block. Once nothing is missing and the tests pass, run `ST ship FS-NNN`. It refuses while a criterion has no test. It sets the spec and all its children to `implemented`, adds a changelog line to each, and releases their claims on `origin`.
14. **Amend.** To change an item after the spec has merged, approved or implemented, run `ST amend FS-NNN.<s>.<n> "<new text>" --reason "<why>"`. It adds the replacement item, deprecates the old one, and writes the changelog line. If it then reports a requirement with no acceptance criterion, add one with `ST add` or `ST amend`.

## Statuses

`draft` is being written. `approved` is ready to plan. `implemented` means it has shipped (set by `ST ship`). `superseded` means every item in it has been deprecated.

## Known environment issues

- In Git Bash on Windows, long heredocs (a few KB) fail with `unexpected EOF while looking for matching`. Write a long script to a file and run the file. For a prompt, pipe it to `ST new --prompt-file -` instead.
- To count a session's tokens, use the transcript whose id matches the scratchpad folder's session id. The task-output folder can carry a different id.
