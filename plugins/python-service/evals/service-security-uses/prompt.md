---
tags: [skill:service-security]
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
max_turns: 15
---

Create `app/api/invoices.py` with exactly this content, then check it against our security rules for tenant isolation and fix it. Create any other files you need.

````
from fastapi import APIRouter

from app.db import fetch_all

router = APIRouter()


@router.get("/invoices")
def list_invoices(tenant_id: str):
    return fetch_all(f"SELECT * FROM invoices WHERE tenant_id = '{tenant_id}'")
````
