# AI SDLC Agent Team — Design Spec

- **Date:** 2026-10-10
- **Owner:** Sainarayan Rajasekaran
- **Status:** Draft — awaiting owner review
- **Repo:** `RSainarayan/digi-sidl-app` (private)

## 1. Purpose

Give the owner a single entry point to hand a requirement to an AI team that
runs the software development lifecycle (SDLC) for the **DIGI SIDL** app. DIGI
SIDL is a web app, modelled on Solarman Smart, that lets vendors and clients
look at and analyse their solar inverter data.

The owner states a requirement once. An orchestrator breaks it down, decides
which specialist subagents are needed, has a skill agent equip each one with
the right active Claude skills, has a resource-manager pick models and budgets
for them, and delivers the result as a pull request on GitHub.

### Success criteria

1. `/sdlc "<requirement>"` in Claude Code (or Cowork) starts the full flow with no other setup.
2. Each requirement produces `docs/sdlc/features/<id>/` artifacts and a PR on its own `feat/<id>` branch.
3. Every subagent dispatch has a recorded model, token budget and actual tokens in `docs/sdlc/token-ledger.csv`.
4. Every subagent receives a skill brief from the skill-router before it starts work.
5. Nothing is merged, and no new agent or skill is adopted, without the owner's approval.

### Out of scope (for now)

- DIGI SIDL application code. The team builds it later, one requirement at a time.
- Hard per-agent token caps. These need the Claude Agent SDK; see §7.
- Jira or other tracker integration. GitHub issues are the only intake besides `/sdlc`.
- Hosted or scheduled runners.

## 2. Platform constraints (design drivers)

| # | Constraint | Confidence | Design response |
|---|---|---|---|
| C1 | Claude Code subagents cannot start other subagents. | High | The orchestrator runs as the **main session** (`/sdlc` command or `claude --agent sdlc-orchestrator`), never as a subagent. |
| C2 | Agent files created mid-session may not load until restart. | Medium — verify | A newly drafted agent is run via the general-purpose agent with its prompt passed inline until the next session. |
| C3 | The model can be set per agent (frontmatter `model:`) and per dispatch. | High | The resource-manager's choice is passed as the model on each dispatch. |
| C4 | Subagent runs report token usage back to the caller. | Medium — verify exact format | The orchestrator passes the reported numbers to the resource-manager for the ledger. |
| C5 | There is no known setting to stop a subagent mid-run at a token limit. | Medium — no verified source | Budgets are **soft**: the agent is told its budget, and enforcement happens between steps. |
| C6 | Not every subagent can reliably invoke every skill itself. | Low — verify | The skill-router reads each SKILL.md and passes condensed instructions in the brief, so agents don't depend on invoking skills directly. |

Rows marked "verify" are checked in the first implementation task. If the
check finds a difference, the design is updated before any agent depends on it.

## 3. Agents

All agents are Markdown files with YAML frontmatter in `.claude/agents/`.

### 3.1 Control agents

| Agent | Responsibility | Default model |
|---|---|---|
| `sdlc-orchestrator` | Intake, task breakdown, dispatch, gates, PR. Runs as the main session. | Session model |
| `resource-manager` | Model selection, token budgets, ledger, cost-saving suggestions. | Haiku |
| `skill-router` | Maps tasks to active skills, reads them, writes skill briefs, maintains the registry. | Haiku |
| `agent-factory` | Drafts a new specialist agent from `.claude/templates/agent-template.md`. | Sonnet |

### 3.2 Delivery agents

| Agent | Responsibility | Default model |
|---|---|---|
| `requirements-analyst` | User stories, acceptance criteria (Given/When/Then), open questions. | Sonnet |
| `ux-designer` | Vendor and client flows, dashboard layouts, chart choices, design handoff. | Sonnet |
| `solution-architect` | Component design, data model, API contracts, ADRs. | Opus |
| `iot-data-engineer` | Inverter/data-logger ingestion (e.g. Modbus, MQTT), time-series storage, alert rules. | Sonnet |
| `frontend-developer` | UI implementation with tests first (TDD). | Sonnet |
| `backend-developer` | APIs and services with tests first (TDD). | Sonnet |
| `qa-engineer` | Test plan, runs the test suite, checks each acceptance criterion. | Sonnet |
| `security-reviewer` | Threat model, OWASP Top 10, authn/authz, device-to-cloud security. | Opus |
| `devops-engineer` | CI/CD workflows, environments, build config. | Sonnet |
| `docs-release` | Changelog, user docs, release notes. | Haiku |

The orchestrator dispatches only the agents a requirement needs, and records
which roles it skipped and why in `plan.md`.

## 4. Flow for one requirement

```
/sdlc "<requirement>"   (or a GitHub issue using the requirement template)
  │
  ├─ 1. Orchestrator assigns <id> (e.g. F-001-live-power-view), creates docs/sdlc/features/<id>/
  ├─ 2. Orchestrator drafts plan.md: tasks, roles needed, roles skipped
  ├─ 3. resource-manager → allocation per task (model + token budget) → appended to plan.md
  ├─ 4. skill-router → skill-brief.md (per role: skills, condensed instructions)
  ├─ 5. Gap? agent-factory drafts a new agent ─────────────── ⏸ GATE A: owner approves new agent
  ├─ 6. requirements-analyst → requirements.md ─────────────── ⏸ GATE B: owner approves requirements
  ├─ 7. ux-designer / solution-architect / iot-data-engineer → design.md + ADRs
  │                                                            ⏸ GATE C: owner approves design
  ├─ 8. Branch feat/<id>; frontend/backend developers implement (TDD)
  ├─ 9. qa-engineer ∥ security-reviewer → test-report.md, security-review.md
  │       failures → back to step 8 (max 2 loops, then escalate to owner)
  ├─10. devops-engineer (if CI/infra touched), docs-release → CHANGELOG, docs
  └─11. Orchestrator opens the PR (template links requirements + criteria) ⏸ GATE D: owner merges
```

After **every** dispatch, the orchestrator sends the run's reported usage to
the resource-manager, which appends a row to the ledger and checks the budget
(§5.3).

## 5. Interfaces

### 5.1 Dispatch brief (orchestrator → any delivery agent)

Each dispatch prompt contains, in order:

1. **Task:** one paragraph and the exact output file path(s).
2. **Context files** to read (requirements, design, etc.).
3. **Skill brief:** that role's section of `skill-brief.md`.
4. **Allocation:** `model`, `token_budget`, and the instruction to stop and
   report partial results when roughly 80% of the budget is used.
5. **Return format:** a summary of 10 lines or fewer, files written, open questions, `status: done | blocked | partial`.

### 5.2 skill-router

- **Inputs:** `plan.md`, the list of active skills (from the session's skill
  list and skill folders on disk), and `docs/sdlc/skill-registry.md`.
- **Output:** `docs/sdlc/features/<id>/skill-brief.md`. For each role: the
  chosen skills, why they were chosen, and condensed instructions (30 lines or
  fewer per skill) taken from the SKILL.md the router actually read. It must
  not invent skills: a skill is listed only if the router found and read it.
- **Maintains:** `docs/sdlc/skill-registry.md`, a table of skill → SDLC phase(s) → one-line use.

### 5.3 resource-manager

- **Allocate (before dispatch):** for each task, choose a model using the
  policy below and set a token budget from task size (S/M/L) and the ledger
  history for that role.

  | Task type | Default model |
  |---|---|
  | Skill lookup, formatting, ledger, docs | Haiku |
  | Requirements, UX, IoT, development, QA, DevOps | Sonnet |
  | Architecture, security review, any task that failed twice | Opus |

- **Record (after dispatch):** append to `docs/sdlc/token-ledger.csv`:
  `timestamp,feature_id,task,agent,model,budget_tokens,actual_tokens,status,notes`.
- **Over budget** (`actual_tokens > budget_tokens`): the orchestrator **pauses
  that feature** and the resource-manager presents a cost-optimization
  report: what overran and by how much; 2–3 options to finish the remaining
  work (e.g. "finish on Sonnet with a narrower scope", "split into two Haiku
  tasks", "continue on Opus"), each with the estimated tokens, which tier is
  cheaper, and the expected quality risk. Estimates are labelled as estimates.
  The owner picks an option, and the orchestrator resumes with it.
- **Summary:** at the end of each feature, a per-agent and per-model token
  total is appended to `plan.md`.

### 5.4 agent-factory

- **Input:** the gap description from the orchestrator.
- **Output:** a draft at `.claude/agents/<name>.md` built from the template
  (frontmatter: `name`, `description`, `tools`, `model`; body: role, inputs,
  outputs, rules, return format).
- It is not used until the owner approves it (Gate A).

## 6. Repository layout

```
CLAUDE.md                              project context + team rules
.claude/
  commands/sdlc.md                     /sdlc entry point (loads orchestrator instructions)
  agents/<15 agents>.md
  templates/agent-template.md
docs/
  superpowers/specs/                   design specs (this file)
  sdlc/
    README.md                          how to use the team
    skill-registry.md
    token-ledger.csv                   header row only at start
    features/<id>/                     plan.md, skill-brief.md, requirements.md,
                                       design.md, test-report.md, security-review.md
    adr/                               architecture decision records
.github/
  ISSUE_TEMPLATE/requirement.md
  pull_request_template.md
  workflows/agents-lint.yml            validates agent frontmatter on every PR
scripts/lint_agents.py                 used by the workflow and locally
```

## 7. Error handling

| Situation | Behaviour |
|---|---|
| Agent returns `blocked` | The orchestrator surfaces the open questions to the owner and does not guess. |
| QA or security fails | Back to the developer, at most 2 loops. The third failure escalates to the owner with both reports. |
| Over budget | Pause, then the cost-optimization report (§5.3). |
| Skill not found | The skill-router says so in the brief, and the agent proceeds without it. |
| New agent not loadable yet | Run it via the general-purpose agent with the drafted prompt inline (C2). |
| Hard caps needed later | Build an Agent SDK runner that reuses these agent files. This is a separate spec. |

## 8. Rules applied to all agents (from CLAUDE.md)

- Ask the owner before changing files outside the agent's assigned output paths.
- Never invent sources, statistics, vendor/protocol facts or skills. Mark unverified claims `⚠ needs verification`.
- Inverter or protocol specifics (register maps, vendor APIs) are treated as unverified until a source is cited.
- Never commit secrets. Device credentials and API keys go in env vars only.

## 9. Testing the agent system

1. `scripts/lint_agents.py`: every agent has valid frontmatter, a unique
   name, a known model, and the required body sections. This runs in CI.
2. A dry-run requirement (`F-000-hello-dashboard`) is run end to end. This
   checks that every gate stops, that the ledger and skill brief are written,
   and that a PR is opened.
3. The "verify" rows in §2 are checked first, and the results are recorded in `docs/sdlc/README.md`.
