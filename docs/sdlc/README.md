# AI SDLC team — how to use it

1. Start OmniRoute (`omniroute`) and make sure a provider is connected.
2. In this folder run `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/start-sdlc.ps1`.
   It checks which models answer, maps Claude Code's haiku/sonnet/opus tiers to them for this window only,
   and starts the orchestrator. If OmniRoute is down it starts plain Claude Code instead.
3. Type `/sdlc "<your requirement>"`. You will be asked to approve: new agents (A), requirements (B), design (C), merge (D).
4. See spend: `python scripts/ledger.py summary <feature-id>`.

## Platform checks
| Check | Date | Result | Evidence |
|---|---|---|---|
| C2 new agent loads mid-session | | pending | |
| C4 subagent token count visible | | pending | |
| C6 subagent can invoke skills | | pending | |
| C8 tier env vars route via OmniRoute | | pending | |
