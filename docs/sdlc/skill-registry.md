# Skill registry

Maintained by the `skill-router` agent. Format: skill · SDLC phase(s) · one-line use · status.

**Seed (2026-10-10):** names copied from the skill list of the owner's Cowork session. They have **not** been read
yet and may not all be installed in local Claude Code. The skill-router must confirm each one (find and read its
SKILL.md) before putting it in a brief, then set status to `read <date>`.

**Update (2026-11-09, F-002):** the skill-router found and read the SKILL.md files below on disk under
`C:\Users\shiva\.claude\plugins\synced\0fe19675-b803-4e51-8151-00b2646d5b8a_b5fb25ba-6c6b-4a69-a1f7-d462664d9b0d\`.
Paths are listed after the table.

| Skill | Phase(s) | Use | Status |
|---|---|---|---|
| product-management:write-spec | requirements | PRD from a problem statement; goals, non-goals, user stories, P0/P1/P2 acceptance criteria (F-002 requirements-analyst) | read 2026-11-09 |
| 10x-Team:product-manager | requirements | prioritisation, scope | unread (seed) |
| design:user-research / design:ux-copy | UX | flows and wording for vendor/client screens | unread (seed) |
| design:accessibility-review | UX, QA | accessibility checks | unread (seed) |
| engineering:system-design / engineering:architecture | architecture | ADR format with options, trade-offs, consequences (F-002 solution-architect uses `architecture`) | read 2026-11-09 (architecture) · system-design unread (seed) |
| fullstack-dev-skills:api-designer | architecture, backend | API contracts | unread (seed) |
| fullstack-dev-skills:embedded-systems | IoT | MCU firmware rules (RTOS, ISR, registers). Weak fit for host-side Python simulators; used for resource, endianness and timing points only (F-002 iot-data-engineer, owner to confirm) | read 2026-11-09 |
| fullstack-dev-skills:cli-developer | backend, architecture | CLI design: subcommands, flags, help text, exit codes, TTY and SIGINT handling | read 2026-11-09 (not assigned in F-002) |
| fullstack-dev-skills:websocket-engineer | IoT, frontend | live inverter data push | unread (seed) |
| fullstack-dev-skills:postgres-pro / 10x-Team:dba | IoT, backend | time-series storage, schema | unread (seed) |
| fullstack-dev-skills:react-expert / fullstack-dev-skills:nextjs-developer | frontend | dashboard UI | unread (seed) |
| dataviz | frontend, UX | power/energy charts | unread (seed) |
| fullstack-dev-skills:spring-boot-engineer / fullstack-dev-skills:fastapi-expert | backend | services (stack decided at Gate C) | unread (seed) |
| fullstack-dev-skills:python-pro | backend | Python 3.11+ typing, pytest, mypy strict, ruff/black, dataclasses (F-002 backend-developer) | read 2026-11-09 |
| superpowers:test-driven-development | frontend, backend | TDD discipline: failing test first, red-green-refactor (F-002 backend-developer) | read 2026-11-09 |
| fullstack-dev-skills:test-master / engineering:testing-strategy | QA | test plans, unit/integration/E2E, flaky tests, coverage, reports (F-002 qa-engineer uses `test-master`) | read 2026-11-09 (test-master) · testing-strategy unread (seed) |
| fullstack-dev-skills:security-reviewer / 10x-Team:security-engineer | security | SAST, secrets scan, dependency audit, severity-rated report (F-002 security-reviewer) | read 2026-11-09 (fullstack-dev-skills) · security-engineer unread (seed) |
| engineering:deploy-checklist / fullstack-dev-skills:devops-engineer | DevOps | CI/CD, release checks. F-002 uses `fullstack-dev-skills:devops-engineer` for the optional CI job | read 2026-11-09 (devops-engineer) · deploy-checklist unread (seed) |
| engineering:documentation | docs-release | README, runbook, changelog, principles for technical docs (F-002 docs-release) | read 2026-11-09 |

## Paths (all under `C:\Users\shiva\.claude\plugins\synced\0fe19675-b803-4e51-8151-00b2646d5b8a_b5fb25ba-6c6b-4a69-a1f7-d462664d9b0d\`)
- product-management:write-spec → `product-management~g2\skills\write-spec\SKILL.md`
- engineering:architecture → `engineering\skills\architecture\SKILL.md`
- engineering:documentation → `engineering\skills\documentation\SKILL.md`
- fullstack-dev-skills:embedded-systems → `fullstack-dev-skills\skills\embedded-systems\SKILL.md`
- fullstack-dev-skills:cli-developer → `fullstack-dev-skills\skills\cli-developer\SKILL.md`
- fullstack-dev-skills:python-pro → `fullstack-dev-skills\skills\python-pro\SKILL.md`
- superpowers:test-driven-development → `6ba53849-2ee0-4cf0-957e-31c122ea1dd1~g2\skills\test-driven-development\SKILL.md`
- fullstack-dev-skills:test-master → `fullstack-dev-skills\skills\test-master\SKILL.md`
- fullstack-dev-skills:security-reviewer → `fullstack-dev-skills\skills\security-reviewer\SKILL.md`
- fullstack-dev-skills:devops-engineer → `fullstack-dev-skills\skills\devops-engineer\SKILL.md`

Older copies of `engineering` skills also exist under `.trash\...\engineering~g2\` (not used).
