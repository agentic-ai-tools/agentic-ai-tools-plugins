---
type: llm
focus: {source: file, path: app/adapters/rates_client.py}
---

PASS if it sets an explicit timeout and retries only timeouts, 5xx, and 429, with backoff and at most 3 attempts.
FAIL if it has no timeout or retries without a bound.
