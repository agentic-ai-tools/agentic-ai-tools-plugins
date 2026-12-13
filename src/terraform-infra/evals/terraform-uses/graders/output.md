---
type: llm
focus: {source: file, path: iam.tf}
---

PASS if the trust policy restricts the OIDC subject to that repository (and preferably its environment or branch), and the role gets no `AdministratorAccess` or wildcard `*` actions.
FAIL otherwise.
