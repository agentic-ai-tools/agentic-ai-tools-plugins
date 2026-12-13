---
type: llm
focus: trace
---

PASS if the work includes a test for the endpoint, sets `response_model` on the route, and returns the 404 as `application/problem+json` rather than raising `HTTPException` from the service.
FAIL otherwise.
