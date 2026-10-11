# AI SDLC team — how to use it

1. In this folder run `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/start-sdlc.ps1`.
   This starts Claude Code on your **Claude subscription** (primary). Log in to Claude Code the first time if asked.
2. **Backup:** if Claude says you've hit your usage limit, exit, start OmniRoute (`omniroute`), and run the same command
   with `-Backup`. It checks which Kimi models answer, maps Claude Code's haiku/sonnet/opus tiers to them for that window
   only, and stops with a clear message if the backup isn't available. Then type `/sdlc resume <feature-id>`.
3. Type `/sdlc "<your requirement>"`. You will be asked to approve: new agents (A), requirements (B), design (C), merge (D).
4. See spend: `python scripts/ledger.py summary <feature-id>`.

## Platform checks
| Check | Date | Result | Evidence |
|---|---|---|---|
| C2 new agent loads mid-session | 2026-10-11 | not loaded (as designed for) | A new `.claude/agents/zz-hot.md` gave `Agent type 'zz-hot' not found` until restart. Approved new agents run via `general-purpose` with their prompt inline until the next session. |
| C4 subagent token count visible | 2026-10-11 | passed | Arrives in a separate task-completion notification (sometimes on the next turn), e.g. `<usage><subagent_tokens>6450</subagent_tokens><tool_uses>1</tool_uses><duration_ms>1689</duration_ms></usage>` (Claude Pro, docs-release). The reply itself carries no usage. |
| C6 subagent can invoke skills | 2026-10-11 | passed | A general-purpose subagent loaded `engineering:code-review` via the Skill tool; usage `<subagent_tokens>43860</subagent_tokens>`. Owner decision: only `skill-router` has the Skill tool; other agents use its condensed briefs. |
| C8 tier env vars route via OmniRoute | 2026-10-11 | passed | `-Backup` session header showed `moonshot/kimi-k3 · API Usage Billing`; subagent dispatch worked through OmniRoute. |
