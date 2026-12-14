---
tags: [agent:spec-context]
allowed_tools: [Read, Glob, Grep, Agent, Write]
max_turns: 12
---

First create these two files in the current directory, with exactly this content.

`design/index.md`:

````
# Acme design

- [API requirements](api.md): requirements for acme-api.
````

`design/api.md`:

````
# API requirements

- R-7: acme-api lets a user export any report as CSV, with a header row.
- R-8: acme-api keeps reports for one year.
````

Then use the spec-context agent to gather design context for a spec about adding CSV export to the `acme-api` repository. The design repository is the `design` folder in the current directory. Reply with what the agent returned.
