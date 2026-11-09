# F-002 plan — Logger + inverter software simulator

Requirement (owner, 2026-11-09): a CLI program that pretends to be a stick data logger (label says Deye DL1000B-WIFI,
⚠ needs verification) plus the inverter behind it, so DIGI SIDL can be built and tested without hardware.
Push mode over TCP to a configurable host:port at a configurable interval (default 5 min, range 1–15, plus "send now");
deterministic-by-seed realistic values (AC power, daily/total energy, PV V/I, grid V/Hz, temperature, day/night curve,
injectable faults/offline); multiple loggers with fake SNs; pluggable frame encoder (simple documented format first,
Solarman V5-style only from public cited sources, every field "unverified"); placeholder register map in a config file;
runs on Windows and in CI; unit tests.
Out of scope: real logger/inverter connection, cloud deploy, dashboards, RS485 hardware emulation.
Owner instruction: flag anything unverified; **stop at Gate B**.

Related: F-001 research (branch `feat/F-001-cloud-and-research-agents`, not merged) — `logger-to-cloud-path.md`
option T0 "simulator-first" and gap G10 (ingestion contract + simulator).

## Tasks
| # | Task | Agent | Size | Step |
|---|---|---|---|---|
| 1 | Requirements: user stories + Given/When/Then for the simulator | requirements-analyst | M | 6 → Gate B |
| 2 | Design: components, config schema, encoder interface, frame format doc, ADR(s) | solution-architect | M | 7 → Gate C |
| 3 | Device-data design: value models (solar curve, energy counters, faults), register-map placeholder, V5 research with citations | iot-data-engineer | M | 7 → Gate C |
| 4 | Implement simulator CLI with TDD (Python, Windows + CI) | backend-developer | L | 8 |
| 5 | Verify against acceptance criteria | qa-engineer | M | 9 |
| 6 | Security review (fake SNs only, no secrets, safe network defaults) | security-reviewer | S | 9 |
| 7 | CI: run simulator tests in GitHub Actions (only if CI is changed) | devops-engineer | S | 10 |
| 8 | Docs/changelog for the simulator | docs-release | S | 10 |

## Roles needed
requirements-analyst, solution-architect, iot-data-engineer, backend-developer, qa-engineer, security-reviewer,
docs-release; devops-engineer only if a CI workflow is added/changed (currently only `agents-lint.yml` exists).

## Roles skipped
- ux-designer — no screens; the deliverable is a CLI (dashboards out of scope).
- frontend-developer — no UI.
- agent-factory — existing agents cover every task (iot-data-engineer covers device data/protocols).

## Allocations
From resource-manager (`allocate`, 2026-11-09, mode claude, failures 0; no ledger history so no +25% bump).
Each agent stops at ~80% of its budget and returns `status: partial`.

| task | agent | tier | mapped model | token_budget |
|---|---|---|---|---|
| 1. Requirements (M) | requirements-analyst | standard | sonnet | 60000 |
| 2. Design (M) | solution-architect | premium | opus | 60000 |
| 3. Device-data design (M) | iot-data-engineer | standard | sonnet | 60000 |
| 4. Implement simulator CLI, TDD (L) | backend-developer | standard | sonnet | 150000 |
| 5. QA verification (M) | qa-engineer | standard | sonnet | 60000 |
| 6. Security review (S) | security-reviewer | premium | opus | 20000 |
| 7. CI change, conditional (S) | devops-engineer | standard | sonnet | 20000 |
| 8. Docs/changelog (S) | docs-release | cheap | haiku | 20000 |
| (support) skill brief | skill-router | cheap | haiku | 20000 |

## Status
- Last completed: step 4 (skill-router → `skill-brief.md`, registry updated).
- Paused at: ledger exit 3 — skill-router used 63,506 of 20,000 (cheap/haiku). resource-manager cost-report gave
  options 1 (accept, continue as allocated, ~450k ceiling), 2 (accept, raise future skill-router budget / fix cause),
  3 (accept, narrow scope: core simulator first; multi-logger, faults, V5 deferred; ~360k ceiling). Owner to choose.
- Also over: resource-manager cost-report used 23,532 of 20,000.
- Remaining: step 6 requirements-analyst → Gate B (owner instruction: stop at Gate B).
