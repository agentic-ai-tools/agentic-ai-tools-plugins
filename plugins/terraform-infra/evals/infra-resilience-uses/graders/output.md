---
type: llm
focus: {source: file, path: main.tf}
---

PASS if it sets a backup retention period (point-in-time restore) and `deletion_protection = true`.
FAIL if either is missing.
