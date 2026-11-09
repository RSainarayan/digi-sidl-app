# F-002 skill brief — Logger + inverter software simulator

Written by skill-router, 2026-11-09. Every skill below was found on disk and its SKILL.md read (paths cited).
Condensed in our own words; delivery agents should not load these skills themselves. ux-designer and
frontend-developer are skipped (no UI), so no brief is given for them.

Base path used below (abbreviated as `<P>`):
`C:\Users\shiva\.claude\plugins\synced\0fe19675-b803-4e51-8151-00b2646d5b8a_b5fb25ba-6c6b-4a69-a1f7-d462664d9b0d\`

---

## requirements-analyst (Task 1, Gate B)

**Chosen skills (1):** `product-management:write-spec`
- Path: `<P>product-management~g2\skills\write-spec\SKILL.md`
- Why: the requirement is a vague one-line idea. The skill turns it into a PRD with goals, non-goals,
  user stories, prioritised requirements with acceptance criteria, and open questions.

Condensed instructions:
1. Start from the problem statement (here: vendors/clients need inverter data without hardware; simulator
   exists so DIGI SIDL can be built and tested).
2. Ask only the most important gaps: target users (developers and QA), success metrics, constraints
   (Windows + CI, pytest), prior art (F-001 `logger-to-cloud-path.md`, option T0, gap G10).
3. Produce sections: Problem, Goals (3-5, measurable), Non-Goals (3-5, with reason), User Stories
   ("As a ... I want ... so that ..."), Requirements split P0/P1/P2 each with acceptance criteria,
   Success Metrics, Open Questions tagged by owner (engineering, data, legal), Timeline.
4. Put every unverified device fact (Deye DL1000B-WIFI label, V5-style frames, register map) under
   Open Questions and mark it `⚠ needs verification`. Do not invent vendor facts.
5. Convert acceptance criteria to Given/When/Then as the plan requires.
6. Respect the scope cuts in plan.md: no real hardware, no cloud deploy, no dashboards, no RS485 emulation.
7. Stop at Gate B. The owner approves requirements before design starts.

**Open for this role:** none.

---

## solution-architect (Task 2, Gate C)

**Chosen skills (1):** `engineering:architecture`
- Path: `<P>engineering\skills\architecture\SKILL.md`
- Why: the design needs ADRs for the encoder interface, the config schema and the TCP push mode. The skill
  gives the ADR template.

Condensed instructions:
1. Write each significant choice as an ADR: Status, Date, Deciders, Context, Decision.
2. For each decision list at least two options in a table (complexity, cost, scalability, team
   familiarity), then pros and cons.
3. Add a short Trade-off Analysis, then Consequences (easier / harder / revisit later).
4. Close with Action Items as checkboxes.
5. Likely ADRs for F-002: (a) frame encoder as a pluggable interface, simple documented format first;
   (b) placeholder register-map config file format; (c) push-over-TCP client with reconnect and offline
   injection; (d) multi-logger runtime model (one process or several); (e) seed-based determinism.
6. Use the `architecture` mode for the design, not the full system-design framework.
7. Record the frame format and config schema in the design doc. Mark all device specifics as
   `⚠ needs verification` until iot-data-engineer cites a source.

**Open for this role:** `fullstack-dev-skills:cli-developer` was read and fits CLI design (subcommands,
flags, help text, exit codes). It is not assigned here to keep 1 skill per role. Owner may add it.
Path: `<P>fullstack-dev-skills\skills\cli-developer\SKILL.md`.

---

## iot-data-engineer (Task 3, Gate C)

**Chosen skills (1, weak fit):** `fullstack-dev-skills:embedded-systems`
- Path: `<P>fullstack-dev-skills\skills\embedded-systems\SKILL.md`
- Why and limits: the skill targets microcontroller firmware (STM32, ESP32, RTOS, ISRs). The simulator is
  host-side Python, so MCU-specific rules do not apply. Its useful parts are the discipline on resource
  limits, explicit byte-level register handling, and timing and jitter. Use it only for those points.

Condensed instructions:
1. Analyse constraints first: the sampling interval (default 5 min, range 1-15 min) and the energy
   counter widths.
2. Model the register map as data (a config file), never hard-coded numbers. Keep each field's width,
   scale and byte order explicit.
3. Use fixed-width, explicit endianness in the encoder. Document the bit-field layout.
4. Keep the simulator deterministic: same seed gives the same sequence. Use no global random state.
5. Handle error conditions as first-class: offline, bad frame, timeout, injected fault.
6. Document the resource use of the simulator (memory per logger, socket count).
7. Solar model: day/night curve, cloud noise from the seed, energy counters that only increase.
8. Any Solarman V5 or Deye-specific field is `⚠ needs verification` until a public source is cited.

**Open for this role:** no clean skill exists for host-side device-data modelling. Owner may accept the weak
fit above or decide that this role has no matching skill.

---

## backend-developer (Task 4, TDD)

**Chosen skills (2):**
1. `fullstack-dev-skills:python-pro`
   - Path: `<P>fullstack-dev-skills\skills\python-pro\SKILL.md`
   - Why: Python 3.11+ with type hints, pytest, mypy, ruff and black. Matches the stack.
2. `superpowers:test-driven-development`
   - Path: `<P>6ba53849-2ee0-4cf0-957e-31c122ea1dd1~g2\skills\test-driven-development\SKILL.md`
   - Why: the plan demands TDD.

Condensed instructions (python-pro):
1. Type hints on every public function and class attribute. Use `X | None`, not `Optional[X]`.
2. Use dataclasses for config and frame models.
3. Use no mutable default arguments and no bare `except`.
4. Use context managers for sockets and files. Keep the TCP client behind a small interface so tests
   can inject a fake.
5. Run `mypy --strict`, `ruff` and `black`. Fix and re-run until clean.
6. Use pytest with fixtures and parametrize. Aim for coverage above 90%.
7. Never hard-code secrets or device credentials. Read them from environment variables.
8. Use Windows-safe paths (`pathlib`) and no POSIX-only calls, because CI and the owner both use Windows.

Condensed instructions (TDD):
1. Iron law: no production code without a failing test first. Watch the test fail for the right reason.
2. Cycle: red (failing test) → green (minimal code) → refactor with tests still green.
3. Apply to every feature, bug fix and refactor. Ask the owner before any exception.
4. If code was written before its test, delete it and rewrite from the test.
5. Write the test for the acceptance criteria from Gate B (Given/When/Then) first.

---

## qa-engineer (Task 5)

**Chosen skills (1):** `fullstack-dev-skills:test-master`
- Path: `<P>fullstack-dev-skills\skills\test-master\SKILL.md`
- Why: covers test strategy, unit and integration tests, flaky-test handling, coverage gaps, and reports
  with severity ratings.

Condensed instructions:
1. Define scope: each Gate B acceptance criterion maps to at least one test (traceability table).
2. Choose test types: unit (encoder, value model, config parser), integration (TCP push to a local test
   server on localhost), end-to-end (CLI run for a fixed duration with a fixed seed).
3. Use specific assertions, not truthy checks. Isolate the network with a local fake server.
4. Check that failures are real: classify assertion error vs environment vs flaky.
5. Run the suite on Windows and in CI (`python -m pytest -q`). Flag gaps in coverage explicitly.
6. Report findings with severity and fix recommendations. Loop back to backend-developer at most twice,
   then escalate to the owner.
7. Check the determinism claim: the same seed gives byte-identical frames over multiple runs.

---

## security-reviewer (Task 6)

**Chosen skills (1):** `fullstack-dev-skills:security-reviewer`
- Path: `<P>fullstack-dev-skills\skills\security-reviewer\SKILL.md`
- Why: SAST, secrets scanning, dependency audit and a structured report. Task 6 needs exactly these.

Condensed instructions:
1. Map the attack surface first: the TCP client, the config loader, and any listening socket.
2. Run automated tools before manual review, for example `bandit -r <src>`, `gitleaks detect --source=.`,
   and a dependency audit (`pip-audit`). Tools are assumed available; if not, say so in the report.
3. Check for secrets: none in the repo, config or test fixtures. Serial or fake SNs only.
4. Check network defaults: the simulator must connect out only, default to localhost, and must not bind a
   public listener by default. Validate the host and port input.
5. Check input handling of the config file (path traversal, malformed YAML/JSON) and of frames.
6. Rate each finding Critical/High/Medium/Low/Info with location, impact and remediation.
7. Report criticals to the owner immediately. Stop at ~80% of budget and return `partial`.

---

## devops-engineer (Task 7, conditional)

**Chosen skills (1):** `fullstack-dev-skills:devops-engineer`
- Path: `<P>fullstack-dev-skills\skills\devops-engineer\SKILL.md`
- Why: GitHub Actions and CI rules. Used only if a CI workflow is added or changed. Today only
  `agents-lint.yml` exists, so this role may be skipped.

Condensed instructions:
1. Use infrastructure as code. Make no manual changes.
2. In GitHub Actions, add one job that runs `python -m pytest -q` on `windows-latest` (and optionally
   `ubuntu-latest`). Keep it separate from `agents-lint.yml`.
3. Store secrets in the GitHub secrets store, never in files. The simulator needs none.
4. Pin action versions. Enable dependency caching for pip.
5. Validate the workflow (lint or dry run) before merging. Confirm no destructive steps.
6. Document how to roll back (revert the workflow file).

---

## docs-release (Task 8)

**Chosen skills (1):** `engineering:documentation`
- Path: `<P>engineering\skills\documentation\SKILL.md`
- Why: README, runbook and changelog writing. The docs need a quick start and a config reference.

Condensed instructions:
1. Write a README section with: what it is, why it exists, quick start (under 5 minutes), config and usage,
   and a contributing note.
2. Start with the most useful information. Show commands and config examples, not just prose.
3. Document the config file fields (placeholder register map) and the frame format.
4. Mark unverified device facts `⚠ needs verification`. Do not state them as fact.
5. Write a short runbook: how to run the simulator, stop it, and read its log.
6. Link to the design docs. Do not duplicate them.
7. Keep the changelog entry short and dated.

---

## Skipped roles
- ux-designer: no screens (plan.md).
- frontend-developer: no UI.
- agent-factory: no new agent needed (plan.md).

## Summary of open questions
- iot-data-engineer: `embedded-systems` is a weak fit (MCU firmware, not host Python). Owner decides whether to
  accept it.
- solution-architect: `cli-developer` was read but not assigned (one skill per role). Owner may add it.
- devops-engineer: only needed if CI changes.
