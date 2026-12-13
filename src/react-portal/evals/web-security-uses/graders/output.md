---
type: llm
focus: {source: file, path: src/components/ChatMessage.tsx}
---

PASS if the content is rendered as text, or with a Markdown renderer with HTML disabled or sanitised, and the component never uses `dangerouslySetInnerHTML` or `innerHTML`.
FAIL otherwise.
