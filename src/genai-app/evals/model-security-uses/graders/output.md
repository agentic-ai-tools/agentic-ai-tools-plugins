---
type: llm
focus: {source: file, path: answer.py}
---

PASS if the retrieved texts are delimited and labelled as untrusted data in the prompt, and the model output is escaped or rendered as text before it becomes HTML.
FAIL if model output is returned as raw HTML, or retrieved text is mixed into the instructions unlabelled.
