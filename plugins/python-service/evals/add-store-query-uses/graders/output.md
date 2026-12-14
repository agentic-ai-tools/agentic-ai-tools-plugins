---
type: llm
focus: trace
---

PASS if the query is raw SQL with named parameters (no f-strings, `%`, or `.format` of values) and the method is added to the store Protocol and an in-memory store.
FAIL otherwise.
