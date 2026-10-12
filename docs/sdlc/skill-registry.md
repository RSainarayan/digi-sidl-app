# Skill registry

Maintained by the `skill-router` agent. Format: skill · SDLC phase(s) · one-line use · status.

**Seed (2026-10-10):** names copied from the skill list of the owner's Cowork session. They have **not** been read
yet and may not all be installed in local Claude Code. The skill-router must confirm each one (find and read its
SKILL.md) before putting it in a brief, then set status to `read <date>`.

| Skill | Phase(s) | Use | Status |
|---|---|---|---|
| product-management:write-spec | requirements | user stories, acceptance criteria | unread (seed) |
| 10x-Team:product-manager | requirements | prioritisation, scope | unread (seed) |
| design:user-research / design:ux-copy | UX | flows and wording for vendor/client screens | unread (seed) |
| design:accessibility-review | UX, QA | accessibility checks | unread (seed) |
| engineering:system-design / engineering:architecture | architecture | components, ADRs | unread (seed) |
| fullstack-dev-skills:api-designer | architecture, backend | API contracts | unread (seed) |
| fullstack-dev-skills:embedded-systems | IoT | device/data-logger side | unread (seed) |
| fullstack-dev-skills:websocket-engineer | IoT, frontend | live inverter data push | unread (seed) |
| fullstack-dev-skills:postgres-pro / 10x-Team:dba | IoT, backend | time-series storage, schema | unread (seed) |
| fullstack-dev-skills:react-expert / fullstack-dev-skills:nextjs-developer | frontend | dashboard UI | unread (seed) |
| dataviz | frontend, UX | power/energy charts | unread (seed) |
| fullstack-dev-skills:spring-boot-engineer / fullstack-dev-skills:fastapi-expert | backend | services (stack decided at Gate C) | unread (seed) |
| superpowers:test-driven-development | frontend, backend | TDD discipline | unread (seed) |
| fullstack-dev-skills:test-master / engineering:testing-strategy | QA | test plans | unread (seed) |
| fullstack-dev-skills:security-reviewer / 10x-Team:security-engineer | security | threat model, OWASP review | unread (seed) |
| engineering:deploy-checklist / fullstack-dev-skills:devops-engineer | DevOps | CI/CD, release checks | unread (seed) |
| engineering:documentation | docs-release | user docs, changelog | unread (seed) |
| jev, jev-triage, jev-documents, jev-eval, jev-act | all agents | classify/score/prioritise decisions (e.g. feature ranking, finding severity) | installed `.claude/skills/` from github.com/wuyoscar/jev-skill @ 48ba080 (MIT); **SIMULATION ONLY** |
| aws-core:aws-deployment, aws-cdk, aws-cloudformation, aws-containers, aws-serverless, aws-iam, aws-secrets-manager, aws-observability, aws-well-architected-review; fullstack-dev-skills:terraform-engineer, cloud-architect, kubernetes-specialist, sre-engineer, monitoring-expert | cloud deploy | cloud-deployment-engineer | unread (seed) |
| aws-core:aws-messaging-and-streaming | IoT | cloud ingestion for iot-data-engineer | unread (seed) |
| product-management:competitive-brief / synthesize-research; fullstack-dev-skills:spec-miner; claude-in-chrome | research | product-reverse-engineer | unread (seed) |

**jev rules (owner decision 2026-10-12):** simulation only. Never set `OPENROUTER_API_KEY` / `TYPESAFE_API_KEY` for it, never
run `jev.py` without `--dry-run`, never send logger credentials or customer/Solarman account data to it. Live use needs the owner's explicit approval.
