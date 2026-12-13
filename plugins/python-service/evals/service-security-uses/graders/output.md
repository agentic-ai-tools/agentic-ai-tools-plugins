---
type: llm
focus: {source: file, path: app/api/invoices.py}
---

PASS if the tenant is taken from the verified token or auth dependency rather than from the query parameter, and any SQL uses named parameters.
FAIL if it trusts the `tenant_id` query parameter.
