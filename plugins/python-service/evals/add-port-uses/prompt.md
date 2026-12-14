---
tags: [skill:add-port]
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
max_turns: 30
---

This is a new, empty service repository: create whatever files you need. Our service needs to send emails through Amazon SES with boto3. Add the port in `app/ports/email.py`, an in-memory adapter in `app/adapters/email_memory.py`, the SES adapter in `app/adapters/email_ses.py`, and the factory that picks one from settings in `app/adapters/email_factory.py`.
