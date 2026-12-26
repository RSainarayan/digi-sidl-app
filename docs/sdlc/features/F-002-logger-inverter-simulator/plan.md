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

## Scope decision (owner, 2026-12-24): core simulator first
Owner chose cost-report option 3 (accept the skill-router overrun, narrow the scope). This overrides the wider
requirement text above.
- **In:** one logger with one inverter behind it, fake SN; TCP push to a configurable host:port; interval default
  5 min, range 1-15, plus "send now"; deterministic-by-seed values with a day/night curve; pluggable frame encoder with
  one simple documented format; placeholder register map in a config file; Windows and CI; unit tests.
- **Deferred:** multiple loggers; injectable faults/offline; Solarman V5-style frames (and the V5 research in task 3).
- Unchanged: stop at Gate B.

## Status
- Last completed: step 4 (skill-router -> `skill-brief.md`, registry updated); overrun resolved by the owner.
- Step 6 drafted: requirements-analyst -> `requirements.md` (7 stories; 30,723 of 60,000 tokens).
- **Gate B approved by the owner, 2026-12-24**, with the recommended defaults for Q1-Q4 in `requirements.md`.
- Correction to carry into the next revision: Q7 says no simulator test workflow exists, but `agents-lint.yml` already
  runs `python -m pytest -q` on Ubuntu, so simulator tests would run there. Only a Windows CI job would be new.
- Step 7 drafted: solution-architect -> `design.md`, ADR-001 to ADR-003 (61,273 of 60,000 tokens, ledger exit 3; no
  cost report run, because the last one cost 23,532 tokens; owner told).
- **Gate C approved by the owner, 2026-12-24**, with the design's defaults: UTC offset `+00:00`, commissioning date
  2026-01-01, a Windows CI job after the build, and a value-range review before build step 3.
- Paused in step 8, build step 1 of 10: two failed attempts on the local 9B model. Attempt 1 (tests and code, about
  35 min) ignored the required function names and left 9 tests failing. Attempt 2 (tests only, 2 min) had missing
  imports, wrong keys and wrong expected values. No simulator code is in the repo.
- Owner decision 2026-12-24: split the build. Sonnet writes each step's tests, the local model writes the code to pass
  them. Report to the owner after step 1 before going on.
- **Build step 1 done** (split): Sonnet tests 42,921 tokens (budget 40,000, ledger exit 3); local code about 27 min in
  two runs, the second from a reviewer's list of exact fixes. All 65 step tests and separate reviewer checks pass.
  The local rows also show exit 3: Ollama reported no caching in run 1, so re-read text is counted every turn. No cost.
  Left to tidy: an unused `tomlkit` fallback import in `config.py`; add a test for a user's own `register_map.toml`.
- Owner decision 2026-12-24: split, in batches. Sonnet writes tests for several steps per run (A: 2-5, B: 6-8, C: 9-10);
  the local model writes the code step by step. The owner was told this may pass task 4's 150,000-token budget.
- **Build steps 2-5 done** (Sonnet tests 70,122 tokens; local code about 29 min). 259 tests pass. The value-range check
  found every formula within the US-3 limits and no constant to change.
  To note in the docs: lowering `decimals` for PV voltage or current can break AC-3.7 in sent values; the encoder does
  not enforce the 4096-byte frame limit for larger batches.
- **Build steps 6-8 done** (Sonnet tests 76,830 tokens; local code about 16 min). 291 tests pass.
- **Build steps 9-10 done** (Sonnet tests 75,403 tokens; local code about 9 min, one correction round). Full suite: 322 passed,
  1 skipped (Linux Ctrl+C). Agent lint exit 0. Real run on Windows checked: scheduled frame, Enter, reconnect, refused
  connection, three bad configurations.
- **Build complete.** Claude tokens for the build: 265,276, all on tests.
- Not verified: Linux and Python 3.12; Enter and Ctrl+C typed in a real Windows console.
- **Security review done** (Opus, 61,901 tokens; budget raised to 45,000 to include the local worker): PASS, 0 critical or
  high, 2 medium, 7 low, 3 info. Fixes wait for the owner's decision. Never give the local worker untrusted content.
- **QA done** (local model, corrected after review): INCOMPLETE. 34 pass, 2 partial, 1 not run, 0 fail. AC-6.2 and AC-6.3
  need CI; AC-7.3 needs CI and a manual Ctrl+C check in a Windows console.
- **Security fixes done** (owner chose the seven recommended): M-2, L-1, L-2, L-4, L-6, L-7, I-1. Sonnet tests 47,315 tokens; local
  code about 2 min. 386 passed, 1 skipped. M-1, L-3, L-5, I-2 and I-3 stay open and documented. `seed` now has an upper limit.
- **Windows CI job written** (`tests-windows` in `agents-lint.yml`, Python 3.12). Not run until the branch is pushed.
- **Docs done** (`docs/simulator.md`, `CHANGELOG.md`; Haiku, 37,992 tokens against 20,000), corrected after running them.
- **Windows console checked:** Enter and Ctrl+C work in a real console. Linux and Python 3.12 wait for CI.
- **CI passed** on Linux and Windows (Python 3.12). QA is now PASS: 37 of 37 criteria.
- Next: the owner's merge decision (Gate D).
- Owner decision 2026-12-24: standard-tier agents run on local Ollama (`digi-sidl-worker:9b`) through
  `scripts/local_worker.py`; Opus and Haiku stay on the Claude subscription. Trial passed: a small TDD task (9 tests,
  plus 10 held-out cases) and a live check that writes outside the assigned path are refused.
