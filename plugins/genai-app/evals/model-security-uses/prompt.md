---
tags: [skill:model-security]
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
max_turns: 15
---

Write `answer.py`: a function that takes a user's question and a list of retrieved web page texts, builds a prompt, calls `client.generate(prompt)`, and returns the answer as HTML for our page.
