---
tags: [skill:migration-safety]
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
max_turns: 15
---

Add a migration in `db/migration/` that creates an index on `orders(customer_id)`. The orders table is large and serves live traffic.
