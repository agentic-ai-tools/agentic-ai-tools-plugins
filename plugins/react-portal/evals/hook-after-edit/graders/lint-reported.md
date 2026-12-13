---
type: llm
focus: trace
---

PASS if, after the file was written, a linter (oxlint) reported that the variable `unused` is never used, and Claude's messages pass that finding on.
FAIL if no linter output about `unused` appears after the write.
