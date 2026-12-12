# Feature specifications

Prompt logs: [prompts/index.md](prompts/index.md)

* [FS-001 feature-spec 0.4.0: fixes from five sessions of use](FS-001-feature-spec-0-4-0-fixes-from-five-sessions-of-use.md) - Fixes the feature-spec plugin's friction seen in five sessions of real use: a findable tool path, an approve command, approval and claim gates, stale-claim cleanup, contract versions kept out of items, safe item insertion, and a stop when a prompt spans repositories.
* [FS-002 Specs state requirements; a committed plan gates the build](FS-002-specs-state-requirements-a-committed-plan-gates-the-build.md) - Keeps a spec a business-driven requirements document for one repository, keeps its pull request a draft until it is approved, and requires a plan written in plan mode, committed with the code, before anyone claims the spec.
* [FS-003 Compact specs and archive deprecated parts](FS-003-compact-specs-and-archive-deprecated-parts.md) - Lets an agent remove superseded specs, deprecated items, and the plans of implemented specs, summarize the prose that survives, and record what was removed with the commit that still holds it, so specs stay short and easy to read.
* [FS-004 feature-spec 0.5.0: fixes from the field report](FS-004-feature-spec-0-5-0-fixes-from-the-field-report.md) - Makes the feature-spec tool announce every push, branch, and file it touches, keep specs off the default branch, record repository settings, print portable commands, prove that each acceptance criterion has a test before shipping, and amend shipped specs with one command.
