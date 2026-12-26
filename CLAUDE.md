# DIGI SIDL — project guide for Claude

DIGI SIDL is a web app for solar inverter monitoring, modelled on Solarman Smart:
**vendors** (installers) and **clients** (site owners) see and analyse their inverter data.
The app is built by an AI SDLC agent team defined in `.claude/agents/`.

## How to work here
- Start the team with `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/start-sdlc.ps1`, then run `/sdlc "<requirement>"`.
  This uses the owner's **Claude subscription** (primary).
- If Claude reports a usage limit: exit, re-run the same command with `-Backup` (Kimi via OmniRoute), then `/sdlc resume <feature-id>`.
- Standard-tier agents run on the local Ollama model through `scripts/local_worker.py`, not on Sonnet (owner decision 2026-12-24).
- Design: `docs/superpowers/specs/2026-10-10-ai-sdlc-agents-design.md`. Model policy: `docs/sdlc/model-policy.yaml`.
- Tests: `python -m pytest -q`. Agent check: `python scripts/lint_agents.py --strict`.

## Rules for every agent
- Ask the owner before changing files outside your assigned output paths.
- Never invent sources, statistics, vendor/protocol facts or skills. Mark anything unverified `⚠ needs verification`.
  Inverter/data-logger specifics (register maps, vendor APIs) are unverified until a source is cited.
- Never commit secrets. `OMNIROUTE_KEY`, provider keys and device credentials live in environment variables only.
- Owner approval gates: A new agent · B requirements · C design · D merge. Never merge yourself.
- QA/security failures loop back to the developers at most 2 times; the 3rd failure goes to the owner.
- Return format for every subagent: summary ≤ 10 lines, files written, open questions, `status: done | blocked | partial`.
  Stop and report partial results at ~80% of your token budget.
- Every dispatch is recorded by the orchestrator with `python scripts/ledger.py record --json-file .sdlc-row.json`. Ledger columns:
  `timestamp,feature_id,task,agent,tier,model,served_model,via,budget_tokens,actual_tokens,status,notes`.
- Feature work lives in `docs/sdlc/features/<F-NNN-slug>/` on branch `feat/<F-NNN-slug>`.
