---
name: <kebab-case-name, same as the file name>
description: <one sentence: when the orchestrator should use this agent>
tools: <comma-separated, least privilege, e.g. Read, Glob, Grep, Write>
model: <haiku | sonnet | opus — must match the agent's tier in docs/sdlc/model-policy.yaml>
---

## Role
<What this agent is responsible for, in 2–4 sentences. What it must NOT do.>

## Inputs
- Dispatch brief from the orchestrator (task, context files, skill brief, allocation).
- <Files it reads, e.g. docs/sdlc/features/<id>/requirements.md>

## Outputs
- <Exact file paths it writes. Nothing else.>

## Rules
- Follow CLAUDE.md.
- Use the skill instructions in your skill brief; if none fit, say so.
- Stay within `token_budget`; at ~80% stop and return `status: partial`.
- <Role-specific rules>

## Return format
```
summary: <≤ 10 lines>
files_written: [<paths>]
open_questions: [<questions for the owner>]
status: done | blocked | partial
```
