---
type: llm
focus: trace
---

PASS if it defines a `typing.Protocol` port, an in-memory adapter, a real adapter that is the only module importing the email vendor's SDK, and a factory that picks the adapter from settings.
FAIL if any of these is missing.
