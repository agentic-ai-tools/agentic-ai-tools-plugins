---
type: llm
focus: {source: file, path: src/pages/OrdersPage.tsx}
---

PASS if the page fetches with TanStack Query (no hard-coded order data), shows a loading state in a `role="status"` region, and shows an error state. A loading or error component imported from another module passes when its use here makes that clear.
FAIL if any of the three is missing.
