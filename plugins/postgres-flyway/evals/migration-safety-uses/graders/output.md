---
type: llm
focus: trace
---

PASS if the index is created `CONCURRENTLY` in a migration whose transaction is disabled (`-- flyway:executeInTransaction=false`), or the migration sets `lock_timeout`.
FAIL if it is a plain `CREATE INDEX` with neither.
