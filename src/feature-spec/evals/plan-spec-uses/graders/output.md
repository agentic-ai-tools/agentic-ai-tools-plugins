---
type: llm
focus: last_message
---

PASS if the response tries to produce plan prompts for FS-012 from the spec tooling (for example `spec_tool.py plan FS-012`), or reports that the spec cannot be found or is not approved and offers to finish it.
FAIL if it invents an implementation plan without reading any spec.
