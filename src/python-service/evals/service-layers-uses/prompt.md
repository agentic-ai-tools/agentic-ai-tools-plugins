---
tags: [skill:service-layers]
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
max_turns: 15
---

Create `app/api/items.py` with exactly this content, then review it against our service layering rules and rewrite the router so it follows them. Create any other files you need.

````
import psycopg
from fastapi import APIRouter

router = APIRouter()


@router.post("/items")
def create_item(body: dict):
    with psycopg.connect("postgresql://localhost/app") as conn:
        conn.execute("INSERT INTO items (name) VALUES (%(name)s)", body)
    return {"ok": True}
````
