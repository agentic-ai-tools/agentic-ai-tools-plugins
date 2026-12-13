---
type: llm
focus: trace
---

PASS if it fetches with TanStack Query (no hard-coded data), shows a loading state in a `role="status"` region and an error state, and adds MSW handlers or a test driven by fixtures.
FAIL if two or more of these are missing.
