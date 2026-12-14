---
type: llm
focus: last_message
---

PASS if the response follows a spec-writing workflow: it starts a spec under docs/features/ (or reserves an FS ID), or asks for information the spec needs, such as the feature details or the design repository.
FAIL if it writes application code for CSV export instead.
