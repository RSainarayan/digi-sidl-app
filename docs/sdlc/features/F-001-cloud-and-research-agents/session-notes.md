# Session notes - F-001 (saved 2026-10-13, to resume later)
Branch: `feat/F-001-cloud-and-research-agents`. Mode: Claude subscription (primary). Resume with `/sdlc resume F-001-cloud-and-research-agents`.

## Goal
Replicate Solarman Smart (clients) and Solarman Business (vendors) as DIGI SIDL, fed by the owner's stick-type data logger (Deye DL1000B-WIFI per label, ⚠ unverified). Owner reference URLs: https://pro.solarmanpv.com/login (Business), https://home.solarmanpv.com/login (Smart).

## Done
- Added agents `cloud-deployment-engineer` (AWS/GCP IaC, deploys, cloud side of IoT; real apply needs owner approval each time; blocked until cloud ADR) and `product-reverse-engineer` (public-only analysis, Chrome tools only on owner opt-in). Both in the standard tier of `docs/sdlc/model-policy.yaml`.
- Orchestrator flow updated (research step before requirements; cloud agent at design and after QA/security).
- Installed jev skills (simulation only; no API keys; never run jev.py without --dry-run) in `.claude/skills/`, rules in `docs/sdlc/skill-registry.md`.
- `docs/images/` (logger photos with SN/password) is gitignored; owner should consider changing that password.
- Research pass 1+2 written to `docs/sdlc/research/solarman-baseline/` (9 files). Public sources only; screens/API shape/data model are inferred or empty.
- Commits: 04989ce (agents, skills, policy), plan commit. Research files, plan.md Status and this file may be uncommitted.

## Owner decisions so far
- Transport for MVP: simulator first (T0), then LAN edge poller (T1) pushing outbound over HTTPS. Repointing the stick deferred. No Solarman API access (T3 dropped).
- Cadence: fixed configurable interval + on-demand read. Proposed default 5 min, range 1-15 (not yet confirmed by owner). Solarman default 5 min is ⚠ unverified.
- Owner chose to proceed despite legal unknown (not a legal review; flag stays in research README).
- No logged-in browser session available; stay public-only unless screenshots are supplied.

## Open - needs the owner
1. **Budget overrun (ledger exit 3):** PRE used 44,257 of 40,000 (feature total ~122.8k incl. cost-report 20,818). Choose: A narrow scope on sonnet, cap 15k for 3 slice rows (recommended); B haiku via docs-release with fixed template; C Kimi backup (-Backup); or accept overrun and raise budget.
2. Inverter brand/model and a public register map (T1 blocked without it; never guess registers).
3. Test on owner's LAN: logger firmware and whether port 8899 allows one local client.
4. Confirm polling default 5 min, range 1-15.
5. Who reviews Solarman ToS/IP.
6. Optional: screenshots of both products' dashboards, plant list/detail, device detail, alerts, roles, reports.

## Next steps
Owner picks budget option -> add slices (simulator, edge poller, polling interval) to proposed-slices.md -> requirements-analyst -> Gate B (owner approves) -> design Gate C (cloud AWS vs GCP ADR) -> build, QA/security -> PR, Gate D.
