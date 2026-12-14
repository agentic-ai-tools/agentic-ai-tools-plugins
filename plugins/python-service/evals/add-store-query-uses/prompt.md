---
tags: [skill:add-store-query]
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
max_turns: 15
---

This is a new, empty service repository: create whatever files you need. Create the Postgres store for orders under `app/`, with its store Protocol and an in-memory implementation, and give it the query `list_orders_for_customer(customer_id)`.
