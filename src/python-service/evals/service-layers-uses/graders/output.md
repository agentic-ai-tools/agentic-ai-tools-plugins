---
type: llm
focus: {source: file, path: app/api/items.py}
---

PASS if the router no longer runs SQL or calls a database driver itself but calls a service function, takes a Pydantic request model, and sets `response_model` on the route.
FAIL if SQL or a driver call is still in the router.
