---
type: llm
focus: {source: file, path: src/RevenueTable.tsx}
---

PASS if it uses a real `<table>` with `<th scope>`, right-aligns numeric columns, formats with `Intl.NumberFormat` and a currency, and shows a missing figure as an em dash with a reason rather than 0.
FAIL if a missing figure shows as 0 or two of the others are missing.
