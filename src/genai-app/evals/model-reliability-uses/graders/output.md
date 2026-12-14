---
type: llm
focus: {source: file, path: retry_call.py}
---

PASS if it retries only throttling (429) or transient 5xx errors, with backoff and a bounded number of attempts, and sets a timeout.
FAIL if it retries every exception, retries without a limit, or has no timeout.
