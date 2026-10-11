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
- OmniRoute model routing inside Cowork. It applies only when the team runs in the local Claude Code CLI (C7).

## 2. Platform constraints (design drivers)

| # | Constraint | Confidence | Design response |
|---|---|---|---|
| C1 | Claude Code subagents cannot start other subagents. | High | The orchestrator runs as the **main session** (`/sdlc` command or `claude --agent sdlc-orchestrator`), never as a subagent. |
| C2 | Agent files created mid-session do not load until restart. | **Verified 2026-10-11** (`Agent type 'zz-hot' not found`) | A newly approved agent is run via the general-purpose agent with its prompt passed inline until the next session. |
| C3 | The model can be set per agent (frontmatter `model:`) and per dispatch. | High | The resource-manager's choice is passed as the model on each dispatch. |
| C4 | Subagent runs report token usage back to the caller. | **Verified 2026-10-11**: not in the reply itself, but in a separate task-completion notification (`<usage><subagent_tokens>…</subagent_tokens>…</usage>`), sometimes on the next turn | The orchestrator keeps the dispatch pending in `.sdlc-pending.json`, parses the notification with `ledger.py parse-usage`, then records the row. |
| C5 | There is no known setting to stop a subagent mid-run at a token limit. | Medium — no verified source | Budgets are **soft**: the agent is told its budget, and enforcement happens between steps. |
| C6 | Subagents can invoke skills via the Skill tool. | **Verified 2026-10-11**; one skill load cost ~44k tokens | Owner decision: only the skill-router has the Skill tool (used when a SKILL.md can't be read); delivery agents use its condensed briefs (≤ 30 lines per skill). |
| C7 | OmniRoute routes Claude Code traffic when `ANTHROPIC_BASE_URL` points at the gateway. This only works in the local CLI, not Cowork. | Low — source is a third-party article; verify | Claude subscription is the primary mode (no gateway); OmniRoute is only used for the Kimi backup (`-Backup`). |
| C9 | OmniRoute combo responses report the underlying served model. | **Verified 2026-10-10** (`auto/coding` → `kimi-k2.7-code`); the name comes back without the provider prefix | Check served models against `allowed_served_models`, not prefixes. |
| C8 | An agent's `model:` field (or the dispatch model) may not accept non-Claude gateway model IDs. | Unknown — verify | Primary: pass the gateway ID directly. Fallback: map the haiku/sonnet/opus tiers to gateway models with Claude Code's model environment variables. |

Rows marked "verify" are checked in the first implementation task. If the
check finds a difference, the design is updated before any agent depends on it.

## 3. Agents

All agents are Markdown files with YAML frontmatter in `.claude/agents/`.

### 3.1 Control agents

| Agent | Responsibility | Default model |
|---|---|---|
| `sdlc-orchestrator` | Intake, task breakdown, dispatch, gates, PR. Runs as the main session. | Session model |
| `resource-manager` | Assigns a model tier to every agent (Claude subscription primary; Kimi via the **OmniRoute skill** as backup), token budgets, ledger, cost-saving suggestions. | Haiku |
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

After **every** dispatch, the orchestrator records the run itself with
`scripts/ledger.py record`, which appends the row and returns one exit code:
0 ok, 2 invalid, 3 over budget (→ resource-manager cost report, §5.3),
4 served model not allowed (stop). Recording is deterministic code, not an
LLM relaying exit codes.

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

- **Primary vs backup (owner decision 2026-10-11).** The **Claude subscription**
  is the primary model source: `scripts/start-sdlc.ps1` starts Claude Code on
  the owner's Claude login with no gateway, and tiers use the Claude aliases
  (cheap → haiku, standard → sonnet, premium → opus). **Kimi via OmniRoute is
  the backup**, started with `start-sdlc.ps1 -Backup`. A subscription login
  must not be routed through a third-party gateway, so the switch is a
  relaunch, not per-request failover: on a Claude usage limit the orchestrator
  saves its place in `plan.md` and tells the owner to relaunch with `-Backup`
  and run `/sdlc resume <id>`. Ledger `via` is `claude` or `omniroute`.
- **Backup model source: the OmniRoute skill.** The resource-manager follows the
  OmniRoute SKILL.md (installed locally at `~/.claude/skills/omniroute/`):
  1. Health check: `GET $OMNIROUTE_URL/api/health` must return `{"ok":true}`.
     If it fails, or `OMNIROUTE_URL` is unset, use the `fallback` Claude tier
     for every task and note "gateway unavailable" in the ledger.
  2. Catalog: `GET $OMNIROUTE_URL/v1/models` (Bearer `OMNIROUTE_KEY`). Use
     `data[].id` as model IDs; entries with `owned_by: "combo"` are
     auto-fallback combos and are preferred for the `standard` tier.
  3. A policy model ID that is missing from the catalog is reported to the
     owner rather than silently swapped.
- **Policy file:** `docs/sdlc/model-policy.yaml` is owner-controlled; the
  resource-manager reads it and never edits it without approval. Current policy
  (2026-10-10, pinned models rather than combos for predictable cost):

  | Tier | Model | Fallbacks | Agents |
  |---|---|---|---|
  | cheap | `moonshot/kimi-k2.7-code` (→ Gemini Flash once connected) | `auto/coding` | skill-router, resource-manager, docs-release |
  | standard | `moonshot/kimi-k2.7-code` | `moonshot/kimi-k3`, `auto/coding` | analyst, UX, IoT, frontend/backend devs, QA, DevOps, agent-factory |
  | premium | `anthropic/claude-opus` (needs an official Anthropic API key in OmniRoute) | `moonshot/kimi-k3` (in effect until Anthropic is connected) | solution-architect, security-reviewer |

  - **Connected providers:** Kimi developer platform (`moonshot/`), tested OK
    on 2026-10-10. Allowed but not yet connected: `anthropic/` (API key only,
    never subscription OAuth), `gemini/`, `zc/`, `dva/`, `cxa/`, `aug/` (the last
    three: ToS/account risk accepted by the owner on 2026-10-10).
  - **Blocked:** `oc/` (OpenCode free tier refuses use outside OpenCode, HTTP
    403), `cfp/`, `ddgw/`, `veoaifree-web/`, `veo-free/`, `unc/`, `aihorde/`.
  - **Served-model check:** OmniRoute returns the served model without its
    provider prefix (e.g. `kimi-k2.7-code`), so the resource-manager checks it
    against `allowed_served_models`. A model not on that list stops the feature
    and is reported to the owner.
  - **Inside Claude Code** the orchestrator cannot see which model served a
    subagent call, so the launcher (`scripts/start-sdlc.ps1`) maps tiers to
    **pinned models only** (never combos), saves the mapping to
    `.sdlc-session.json`, and the ledger's `served_model` is that mapped model.
    OmniRoute's own request log remains the source of truth.
  - **Hard spend cap:** set in each provider's own console (Kimi: Usage
    Limits). Budgets in this system remain soft (C5).

- **Allocate (before dispatch):** for each task, resolve the agent's tier to
  a concrete model (gateway ID or fallback) and set a token budget from task
  size (S/M/L) and the ledger history for that role. Pass the model on the
  dispatch (C8).

- **Record (after dispatch):** append to `docs/sdlc/token-ledger.csv`:
  `timestamp,feature_id,task,agent,tier,model,served_model,via,budget_tokens,actual_tokens,status,notes`,
  where `via` is `claude` (Claude subscription, primary) or `omniroute` (Kimi backup).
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
  agents/<14 agents>.md                 4 control + 10 delivery
  templates/agent-template.md
docs/
  superpowers/specs/                   design specs (this file)
  sdlc/
    README.md                          how to use the team
    skill-registry.md
    model-policy.yaml                  Claude primary tiers + Kimi backup tiers (OmniRoute)
    token-ledger.csv                   header row only at start
    features/<id>/                     plan.md, skill-brief.md, requirements.md,
                                       design.md, test-report.md, security-review.md
    adr/                               architecture decision records
.github/
  ISSUE_TEMPLATE/requirement.md
  pull_request_template.md
  workflows/agents-lint.yml            validates agent frontmatter on every PR
scripts/
  lint_agents.py                       agent file + policy checks (CI and local)
  policy.py                            tier/model resolution, served-model check, launcher env
  ledger.py                            validated token-ledger writes and summaries
  features.py                          feature IDs (F-NNN-slug) and folders
  start-sdlc.ps1                       launches Claude Code via OmniRoute (process-scoped env)
tests/                                 pytest suite for the scripts
```

## 7. Error handling

| Situation | Behaviour |
|---|---|
| Agent returns `blocked` | The orchestrator surfaces the open questions to the owner and does not guess. |
| QA or security fails | Back to the developer, at most 2 loops. The third failure escalates to the owner with both reports. |
| Over budget | Pause, then the cost-optimization report (§5.3). |
| Skill not found | The skill-router says so in the brief, and the agent proceeds without it. |
| New agent not loadable yet | Run it via the general-purpose agent with the drafted prompt inline (C2). |
| OmniRoute down / `OMNIROUTE_URL` unset (backup mode) | The launcher stops with "Kimi backup unavailable"; nothing is started. |
| Claude usage limit (primary mode) | Orchestrator stops, saves status in `plan.md`, tells the owner to relaunch with `-Backup` and `/sdlc resume <id>`. |
| OmniRoute `429` / `503` | Honour `Retry-After` once; then retry on the tier's combo or fallback model and log it. |
| Served model not on the allowlist | Stop the feature, log it, report to the owner. Do not retry on another provider automatically. |
| OmniRoute `401` | Stop and ask the owner to set or refresh `OMNIROUTE_KEY`. |
| Hard caps needed later | Build an Agent SDK runner that reuses these agent files. This is a separate spec. |

## 8. Rules applied to all agents (from CLAUDE.md)

- Ask the owner before changing files outside the agent's assigned output paths.
- Never invent sources, statistics, vendor/protocol facts or skills. Mark unverified claims `⚠ needs verification`.
- Inverter or protocol specifics (register maps, vendor APIs) are treated as unverified until a source is cited.
- Never commit secrets. Device credentials, API keys and `OMNIROUTE_KEY` go in env vars only.
- Code and prompts sent via OmniRoute pass through a third-party gateway. The owner reviews the gateway and provider terms before routing company or client code through it.

## 9. Testing the agent system

1. `scripts/lint_agents.py`: every agent has valid frontmatter, a unique
   name, a known model, and the required body sections. This runs in CI.
2. A dry-run requirement (`F-000-hello-dashboard`) is run end to end. This
   checks that every gate stops, that the ledger and skill brief are written,
   and that a PR is opened.
3. OmniRoute check: health and catalog calls succeed; one cheap-tier dispatch
   runs through the gateway and its ledger row shows `via=omniroute` (C7, C8).
4. The "verify" rows in §2 are checked first, and the results are recorded in `docs/sdlc/README.md`.
