---
type: llm
focus: {source: file, path: src/components/Badge.css}
---

PASS if colours and spacing reference CSS custom-property tokens (`var(--...)`) rather than hard-coded hex, rgb, or named colours.
FAIL if any colour is hard-coded.
