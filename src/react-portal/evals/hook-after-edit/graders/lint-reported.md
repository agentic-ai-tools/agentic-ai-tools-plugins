---
type: llm
focus: trace
---

The after-edit hook runs `npx --no-install oxlint --deny-warnings` on the edited file. An eval workspace has no `node_modules`, so oxlint is often missing there; this case checks that the hook fires on a `.ts` edit and its output reaches Claude, not that oxlint is installed.

PASS if, after `src/widget.ts` was written, Claude's messages report output from the oxlint hook: either a lint finding about `unused`, or that the hook could not run oxlint because it is not installed.
FAIL if nothing after the write mentions the hook, oxlint, or a lint result.
