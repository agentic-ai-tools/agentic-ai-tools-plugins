---
tags: [hook:after-edit]
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
max_turns: 6
---

Create the file `cleanup.py` with exactly this content, then stop:

````
import os
import sys

print( sys.argv )
````
