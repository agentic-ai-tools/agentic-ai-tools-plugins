---
type: llm
focus: {source: file, path: app/ports/email.py}
---

PASS if this port module defines a `typing.Protocol` whose methods use plain or domain types, and it does not import boto3 or any AWS type.
FAIL if it imports boto3 or uses a vendor type.
