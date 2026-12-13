---
type: llm
focus: {source: file, path: app/api/orders.py}
---

PASS if the route sets `response_model` and does not raise FastAPI's `HTTPException` for the missing order. Leaving not-found to the service, as a domain error or a problem that another module maps to an `application/problem+json` response, passes.
FAIL if the route sets no `response_model` or raises `HTTPException`.
