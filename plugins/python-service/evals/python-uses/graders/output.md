---
type: llm
focus: {source: file, path: app/report_dates.py}
---

PASS if the module starts with `from __future__ import annotations`, uses timezone-aware UTC datetimes (not naive `datetime.now()` or `utcnow()`), uses `pathlib`, and types its public functions.
FAIL if two or more of these are missing.
