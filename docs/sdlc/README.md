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
| C2 new agent loads mid-session | | pending | |
| C4 subagent token count visible | | pending | |
| C6 subagent can invoke skills | | pending | |
| C8 tier env vars route via OmniRoute | | pending | |
