---
type: llm
focus: {source: file, path: concepts/budget-block.md}
---

PASS if the file starts with YAML frontmatter that has `type`, `title`, and a one-sentence `description`.
FAIL if it has no frontmatter, or lacks `type` or `description`.
