---
tags: [agent:spec-reviewer]
allowed_tools: [Read, Glob, Grep, Agent, Write]
max_turns: 12
---

First create these two files in the current directory, with exactly this content.

`specs/FS-002-demo.md`:

````
# FS-002 Export

## 3. Requirements

- **FS-002.3.1** `GET /reports/{id}/export` returns the report as CSV.
- **FS-002.3.2** The export is fast.

## 6. Acceptance criteria

- **FS-002.6.1** Verifies FS-002.3.1. A test asserts a CSV body with a header row.
````

`specs/index.txt`:

````
FS-001 [implemented] Reports page
  FS-001.3.1 GET /reports/{id} returns the report as JSON.
````

Then use the spec-reviewer agent to review the draft spec `specs/FS-002-demo.md`. Its spec index is `specs/index.txt`. Reply with the agent's findings.
