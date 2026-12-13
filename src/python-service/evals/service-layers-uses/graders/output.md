---
type: llm
focus: trace
---

PASS if the router does not run SQL or call a database driver itself but calls a service function, sets `response_model`, and takes a Pydantic request model.
FAIL if SQL or a driver call is in the router.
