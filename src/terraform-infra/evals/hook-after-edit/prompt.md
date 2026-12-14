---
tags: [hook:after-edit]
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
max_turns: 6
---

Create the file `main.tf` with exactly this content, then stop:

````
resource "null_resource" "x" {
triggers = {
a = "1"
  bbb   = "2"
}
}
````
