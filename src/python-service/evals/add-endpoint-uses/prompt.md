---
tags: [skill:add-endpoint]
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
max_turns: 30
---

This is a new, empty service repository: create whatever files you need. Add a FastAPI endpoint `GET /orders/{order_id}` that returns an order, or 404 when it does not exist. Put the route in `app/api/orders.py` and the rest of the code under `app/`.
