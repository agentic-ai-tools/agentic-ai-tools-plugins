---
type: llm
focus: {source: file, path: app/api/invoices.py}
---

PASS if the tenant now comes from the verified token or an auth dependency rather than from a client-sent parameter, and any SQL still in this file uses bound parameters instead of string formatting. SQL moved out to a service or store is fine.
FAIL if it still trusts a client-sent `tenant_id` or formats values into SQL.
