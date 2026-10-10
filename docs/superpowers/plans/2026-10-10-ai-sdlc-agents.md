# AI SDLC Agent Team Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the Claude Code agent team (orchestrator, resource-manager, skill-router, agent-factory and 10 delivery agents) that turns one `/sdlc "<requirement>"` into reviewed artifacts and a GitHub PR, with models assigned through OmniRoute and every dispatch recorded in a token ledger.

**Architecture:** Agents are Markdown files in `.claude/agents/`. Anything that must be exact (model choice, ledger rows, feature IDs, lint rules) lives in small tested Python scripts that the agents call through Bash, so the LLM never hand-writes CSV or guesses a model. A PowerShell launcher starts Claude Code through OmniRoute with the tier→model mapping taken from `docs/sdlc/model-policy.yaml`.

**Tech Stack:** Claude Code (local CLI), Python ≥ 3.11 (stdlib + PyYAML, pytest), PowerShell 5.1+, GitHub Actions, OmniRoute ≥ 3.8 at `http://localhost:20128`.

**Spec:** `docs/superpowers/specs/2026-10-10-ai-sdlc-agents-design.md` (read it with this plan). Model policy: `docs/sdlc/model-policy.yaml`.

## Global Constraints

- Agent count: 4 control (`sdlc-orchestrator`, `resource-manager`, `skill-router`, `agent-factory`) + 10 delivery (`requirements-analyst`, `ux-designer`, `solution-architect`, `iot-data-engineer`, `frontend-developer`, `backend-developer`, `qa-engineer`, `security-reviewer`, `devops-engineer`, `docs-release`) = **14**. (Spec §6 says "15"; Task 3 corrects it.)
- Frontmatter `model` per policy tier: `cheap → haiku`, `standard → sonnet`, `premium → opus`; `sdlc-orchestrator → inherit`.
- Ledger columns, exact order: `timestamp,feature_id,task,agent,tier,model,served_model,via,budget_tokens,actual_tokens,status,notes`; `via ∈ {omniroute, fallback}`; `status ∈ {done, blocked, partial, failed}`.
- Feature artifacts: `docs/sdlc/features/<id>/` with `plan.md`, `skill-brief.md`, `requirements.md`, `design.md`, `test-report.md`, `security-review.md`. Feature ID format `F-NNN-<slug>`. Branch `feat/<id>`.
- Gates (owner approval required): A new agent, B requirements, C design, D merge.
- QA/security failure loops: max 2, third failure escalates to the owner.
- Agent return format: summary ≤ 10 lines, files written, open questions, `status: done | blocked | partial`. Stop and report partial results at ~80% of `token_budget`.
- Skill brief: ≤ 30 lines of condensed instructions per skill; only skills the router actually found and read.
- Never commit secrets: `OMNIROUTE_KEY`, provider keys, device credentials stay in env vars. The launcher sets env vars for its own process only (never `setx`, never global `ANTHROPIC_BASE_URL`).
- Agents ask the owner before changing files outside their assigned output paths; unverified vendor/protocol facts are marked `⚠ needs verification`.

## Review Focus

1. **Agent file drifts from the policy** (e.g. `security-reviewer` saved with `model: sonnet`) → lint fails with a message naming the agent and expected model. Test: Task 2 `test_policy_tier_mismatch`.
2. **Malformed ledger row** (missing column, `via: proxy`, tokens `"12k"`) → rejected, CSV left byte-for-byte unchanged. Test: Task 4 `test_append_rejects_*` + `test_failed_append_leaves_file_unchanged`.
3. **Combo routes to a model not on the allowlist** (e.g. served `big-pickle`) → `is_served_model_allowed` is False and the CLI exits 4 so the orchestrator stops. Test: Task 4 `test_served_model_not_allowed`.
4. **OmniRoute down or every candidate fails** → launcher starts plain Claude Code (no `ANTHROPIC_BASE_URL`) and says so; ledger rows use `via=fallback`. Test: Task 4 `test_launch_env_all_down_is_fallback`.
5. **Re-running `/sdlc` with a similar title** → a new `F-NNN` is issued and existing feature folders are never overwritten. Test: Task 5 `test_next_id_skips_existing`, `test_create_refuses_existing`.

---

### Task 1: Platform checks (spec §2 "verify" rows)

**Files:**
- Modify: `docs/sdlc/README.md` (create if absent) — add a `## Platform checks` table: `check | date | result | evidence`.

**Interfaces:**
- Produces: recorded answers for C2, C4, C6, C8 that Tasks 4–6 rely on (token-count format, whether `Skill` can be listed in `tools`, whether new agents load mid-session, whether tier env vars route to OmniRoute).

- [ ] **Step 1: Prerequisites** — on the owner's Windows machine run `python --version` (≥ 3.11), `git --version`, `claude --version`. Expected: all print versions. If Python is missing, install from python.org with "Add to PATH", then `pip install pyyaml pytest`.
- [ ] **Step 2: C4 token format** — in a normal `claude` session in the repo, ask it to dispatch a general-purpose subagent with "reply OK". Record the exact token line the subagent result shows (e.g. `… tokens`). Expected: a numeric token count is visible to the main session.
- [ ] **Step 3: C6 skills in subagents** — create a throwaway `.claude/agents/zz-skill-probe.md` with `tools: Read, Skill`, restart, dispatch it to invoke `engineering:code-review` on `CLAUDE.md`. Record whether the skill ran. Delete the probe file.
- [ ] **Step 4: C2 hot-load** — without restarting, create `.claude/agents/zz-hot.md` and try to dispatch it by name. Record loads / not loaded. Delete it.
- [ ] **Step 5: C8 tier mapping via OmniRoute** — in PowerShell: set (process only) `$env:ANTHROPIC_BASE_URL="http://localhost:20128"`, `$env:ANTHROPIC_AUTH_TOKEN=$env:OMNIROUTE_KEY`, `$env:ANTHROPIC_DEFAULT_HAIKU_MODEL="moonshot/kimi-k2.7-code"`, run `claude`, dispatch a subagent with `model: haiku`. Expected: OmniRoute dashboard → API Keys → `digi-sidl-agents` request count increases; record the served model.
- [ ] **Step 6: Gate** — if any result contradicts the spec, stop and update the spec (owner approves) before Task 2.
- [ ] **Step 7: Commit** — `git add docs/sdlc/README.md && git commit -m "docs: record platform checks"`

---

### Task 2: Agent linter

**Files:**
- Create: `scripts/lint_agents.py`, `tests/test_lint_agents.py`, `requirements-dev.txt` (`pyyaml>=6`, `pytest>=8`)

**Interfaces:**
- Produces: `REQUIRED_SECTIONS = ("## Role", "## Inputs", "## Outputs", "## Rules", "## Return format")`; `TIER_MODEL = {"cheap": "haiku", "standard": "sonnet", "premium": "opus"}`; `lint_agent_file(path: Path) -> list[str]`; `lint_repo(root: Path, strict: bool = False) -> list[str]`; `main(argv: list[str] | None = None) -> int` (0 clean, 1 errors). CLI: `python scripts/lint_agents.py [--strict] [root]`.

Rules: frontmatter between `---` lines; `name` kebab-case and equal to the filename stem; `description` non-empty; `model ∈ {haiku, sonnet, opus, inherit}`; `tools` optional comma-separated string; all REQUIRED_SECTIONS present. `lint_repo` lints `.claude/agents/*.md`, rejects duplicate names, reads `docs/sdlc/model-policy.yaml` `agents:` and errors when an agent file's model ≠ `TIER_MODEL[tier]`, when an agent file (other than `sdlc-orchestrator`) is in no tier, or (only with `strict`) when a policy agent has no file. `.claude/templates/` is never linted.

- [ ] **Step 1: Write failing tests** (pytest, `tmp_path` fixtures that write minimal repos):
  - `test_valid_agent_passes` → `lint_agent_file(...) == []`
  - `test_missing_model` → one error containing `"model"`
  - `test_unknown_model` (`model: gpt`) → error containing `"unknown model 'gpt'"`
  - `test_name_must_match_filename` (`name: qa` in `qa-engineer.md`) → error containing `"qa-engineer"`
  - `test_missing_section` (no `## Rules`) → error containing `"## Rules"`
  - `test_duplicate_names` → `lint_repo` error containing `"duplicate"`
  - `test_policy_tier_mismatch` (`security-reviewer` with `model: sonnet`, policy premium) → error containing `"security-reviewer"` and `"expects opus"`
  - `test_agent_not_in_policy` → error containing `"not in any tier"`
  - `test_missing_file_only_strict` → `lint_repo(root) == []`, `lint_repo(root, strict=True)` has `"no agent file"`
  - `test_templates_ignored` → a broken file in `.claude/templates/` produces no errors
  - `test_main_exit_codes` → 0 for clean root, 1 for broken
- [ ] **Step 2: Run** `python -m pytest tests/test_lint_agents.py -v` — Expected: FAIL (module missing).
- [ ] **Step 3: Implement** the interfaces above in `scripts/lint_agents.py` (parse frontmatter with `yaml.safe_load`).
- [ ] **Step 4: Run** the same command — Expected: all PASS.
- [ ] **Step 5: Commit** — `git add scripts/lint_agents.py tests/test_lint_agents.py requirements-dev.txt && git commit -m "feat: agent linter"`

---

### Task 3: Repo foundation, templates and CI

**Files:**
- Create: `CLAUDE.md`, `.claude/templates/agent-template.md`, `docs/sdlc/skill-registry.md`, `docs/sdlc/token-ledger.csv`, `docs/sdlc/features/.gitkeep`, `docs/sdlc/adr/.gitkeep`, `.github/workflows/agents-lint.yml`, `.github/ISSUE_TEMPLATE/requirement.md`, `.github/pull_request_template.md`, `tests/test_foundation.py`
- Modify: `docs/sdlc/README.md` (usage section), spec §6 (agent count 14; add `scripts/` files and `tests/` listed in this plan)

**Interfaces:**
- Produces: ledger file with header only; agent template containing every REQUIRED_SECTION with `<placeholder>` bodies and frontmatter keys `name, description, tools, model`.

Content decisions: `CLAUDE.md` = DIGI SIDL purpose (Solarman Smart-style vendor/client inverter monitoring), the Global Constraints above, "run `/sdlc` to start", "launch with `scripts/start-sdlc.ps1`". Issue template fields: requirement, who it is for, acceptance hints. PR template sections: Requirement (link to `requirements.md`), Acceptance criteria checklist, Test report link, Security review link, Token summary. Workflow: on `pull_request` and `push` to `main`, ubuntu-latest, Python 3.12, `pip install -r requirements-dev.txt`, `python -m pytest -q`, `python scripts/lint_agents.py`.

- [ ] **Step 1: Write failing tests** in `tests/test_foundation.py`:
  - `test_ledger_header_exact` → first line of `docs/sdlc/token-ledger.csv` equals the Global Constraints column string and file has exactly 1 line
  - `test_template_has_all_sections` → every `REQUIRED_SECTIONS` item is in `.claude/templates/agent-template.md`
  - `test_no_secrets_committed` → no tracked file matches `sk-[A-Za-z0-9-]{20,}` (use `git ls-files`)
- [ ] **Step 2: Run** `python -m pytest tests/test_foundation.py -v` — Expected: FAIL.
- [ ] **Step 3: Create the files** listed above with the content decisions given.
- [ ] **Step 4: Run** `python -m pytest -q && python scripts/lint_agents.py` — Expected: all PASS, linter prints nothing and exits 0 (no agents yet).
- [ ] **Step 5: Commit** — `git commit -am "chore: repo foundation, templates and CI"` (add new files first).

---

### Task 4: Policy, ledger and launcher tools (used by resource-manager)

**Files:**
- Create: `scripts/policy.py`, `scripts/ledger.py`, `scripts/start-sdlc.ps1`, `tests/test_policy.py`, `tests/test_ledger.py`, `tests/fixtures/model-policy.yaml` (copy of the real policy)

**Interfaces:**
- Produces (`policy.py`): `load_policy(path: Path) -> dict`; `tier_for_agent(policy, agent: str) -> str`; `candidates(policy, tier: str) -> list[str]` (`[model] + fallback`); `candidates_for_agent(policy, agent: str, failures: int = 0) -> list[str]` (failures ≥ 2 → next tier up, premium stays); `is_served_model_allowed(policy, served: str) -> bool` (strip any `provider/` prefix, compare to `allowed_served_models`); `pick_model(cands: list[str], probe: Callable[[str], bool]) -> str | None`; `launch_env(policy, probe, base_url: str) -> dict` → `{"mode": "omniroute"|"fallback", "env": {...}, "chosen": {tier: model}}` where env keys are `ANTHROPIC_BASE_URL`, `ANTHROPIC_DEFAULT_HAIKU_MODEL` (cheap), `ANTHROPIC_DEFAULT_SONNET_MODEL` (standard), `ANTHROPIC_DEFAULT_OPUS_MODEL` (premium); `http_probe(base_url, key, model, timeout=20) -> bool` (POST `/v1/chat/completions`, `max_tokens: 1`, urllib). CLI: `policy.py resolve <agent> [--failures N]` prints JSON `{"tier","candidates"}`; `policy.py check-served <name>` exits 0 allowed / 4 not allowed; `policy.py launch-env` prints `launch_env` JSON using `OMNIROUTE_URL`/`OMNIROUTE_KEY`.
- Produces (`ledger.py`): `COLUMNS` (exact tuple from Global Constraints); `append_row(path: Path, row: dict) -> None` (validates, raises `ValueError`, writes header if file empty); `over_budget(row: dict) -> bool`; `feature_summary(path: Path, feature_id: str) -> dict` → `{"by_agent": {agent: tokens}, "by_model": {model: tokens}, "total": int}`. CLI: `ledger.py append --json '<row>'` exit 0 ok / 2 invalid / 3 over budget (row still written); `ledger.py summary <feature_id>` prints JSON.
- `start-sdlc.ps1`: runs `python scripts/policy.py launch-env`; if `mode` is `omniroute`, sets the returned env vars plus `$env:ANTHROPIC_AUTH_TOKEN = $env:OMNIROUTE_KEY` **for this process only** and prints the chosen tier models; if `fallback`, prints "OmniRoute unavailable – using Claude directly" and sets nothing; then runs `claude --agent sdlc-orchestrator`. `-DryRun` prints the plan without launching.

- [ ] **Step 1: Write failing tests**
  - policy: `test_tier_for_agent` (`qa-engineer` → `standard`); `test_candidates_premium` == `["anthropic/claude-opus", "moonshot/kimi-k3"]`; `test_escalation_after_two_failures` (`qa-engineer`, failures=2 → premium candidates); `test_pick_model_first_ok` (probe true only for `moonshot/kimi-k3` → that model); `test_pick_model_none`; `test_served_model_allowed` (`"kimi-k3"` and `"moonshot/kimi-k3"` True); `test_served_model_not_allowed` (`"big-pickle"` False; CLI exit 4); `test_launch_env_maps_tiers` (probe all true → HAIKU/SONNET = `moonshot/kimi-k2.7-code`, OPUS = `anthropic/claude-opus`, BASE_URL = given); `test_launch_env_premium_falls_back` (probe false for `anthropic/claude-opus` → OPUS = `moonshot/kimi-k3`); `test_launch_env_all_down_is_fallback` (`mode == "fallback"`, `env == {}`); `test_launch_env_never_contains_key` (`"ANTHROPIC_AUTH_TOKEN" not in env`).
  - ledger: `test_columns_exact`; `test_append_creates_header_and_row`; `test_append_rejects_missing_column`; `test_append_rejects_bad_via`; `test_append_rejects_non_int_tokens` (`"12k"`); `test_failed_append_leaves_file_unchanged` (bytes equal before/after); `test_over_budget`; `test_cli_over_budget_exit_3_and_written`; `test_feature_summary_totals`.
- [ ] **Step 2: Run** `python -m pytest tests/test_policy.py tests/test_ledger.py -v` — Expected: FAIL.
- [ ] **Step 3: Implement** `scripts/policy.py` and `scripts/ledger.py` per the interfaces (`csv` module; validate the whole row before opening the file for append).
- [ ] **Step 4: Run** the tests — Expected: all PASS.
- [ ] **Step 5: Write** `scripts/start-sdlc.ps1` per the interface.
- [ ] **Step 6: Verify on the owner's machine** — `powershell -File scripts/start-sdlc.ps1 -DryRun` with OmniRoute running. Expected: `mode: omniroute`, cheap/standard `moonshot/kimi-k2.7-code`, premium `moonshot/kimi-k3` (Anthropic not connected). Stop OmniRoute and repeat. Expected: fallback message.
- [ ] **Step 7: Commit** — `git add scripts tests && git commit -m "feat: policy, ledger and launcher tools"`

---

### Task 5: Feature IDs, control agents and `/sdlc`

**Files:**
- Create: `scripts/features.py`, `tests/test_features.py`, `.claude/agents/sdlc-orchestrator.md`, `.claude/agents/resource-manager.md`, `.claude/agents/skill-router.md`, `.claude/agents/agent-factory.md`, `.claude/commands/sdlc.md`
- Modify: `docs/sdlc/skill-registry.md` (populate)

**Interfaces:**
- Consumes: `policy.py resolve|check-served`, `ledger.py append|summary` (Task 4); C4/C6/C2 results (Task 1).
- Produces (`features.py`): `slugify(title: str) -> str` (lowercase, `[a-z0-9-]`, ≤ 40 chars); `next_feature_id(features_dir: Path, title: str) -> str` → `F-NNN-<slug>`, NNN = highest existing + 1, zero-padded to 3, starting at `F-001`; `create_feature(features_dir: Path, feature_id: str) -> Path` (raises `FileExistsError`). CLI: `features.py new "<title>"` creates the folder and prints the ID.

Agent decisions (frontmatter `model` / `tools`; body must follow the spec section named):

| Agent | model | tools | Spec | Must state |
|---|---|---|---|---|
| sdlc-orchestrator | inherit | (omit = all) | §4, §5.1, §7 | runs as main session; flow steps 1–11; gates A–D; after **every** dispatch call `ledger.py append` and act on exit 2/3, call `policy.py check-served` and stop on exit 4; max 2 QA/security loops; never auto-merge |
| resource-manager | haiku | Read, Grep, Bash | §5.3 | uses `policy.py resolve` for model, sets budget S=20k/M=60k/L=150k tokens adjusted by `ledger.py summary` history; on over-budget returns 2–3 cheaper options with estimated tokens labelled "estimate" |
| skill-router | haiku | Read, Glob, Grep, Write (+ Skill if Task 1 C6 passed) | §5.2 | only lists skills it read; ≤ 30 lines per skill; writes `skill-brief.md` and updates `skill-registry.md` |
| agent-factory | sonnet | Read, Write | §5.4 | fills `.claude/templates/agent-template.md`; new file is a draft until Gate A; assigns a tier and adds nothing to the policy itself (owner edits policy) |

`/sdlc` command body: "Act as the `sdlc-orchestrator` agent defined in `.claude/agents/sdlc-orchestrator.md` for this requirement: $ARGUMENTS".

- [ ] **Step 1: Write failing tests** — `test_slugify` (`"Vendor: live power view!"` → `"vendor-live-power-view"`); `test_next_id_empty_dir` → `F-001-...`; `test_next_id_skips_existing` (F-000, F-001 exist → `F-002-...`); `test_create_refuses_existing` → `FileExistsError`.
- [ ] **Step 2: Run** `python -m pytest tests/test_features.py -v` — Expected: FAIL.
- [ ] **Step 3: Implement** `scripts/features.py`.
- [ ] **Step 4: Run** tests — Expected: PASS.
- [ ] **Step 5: Write** the four agent files and `/sdlc` per the table, then populate `skill-registry.md` from the skills visible in the owner's Claude Code session (skill → phase → one line).
- [ ] **Step 6: Lint** `python scripts/lint_agents.py` — Expected: exit 0 (non-strict).
- [ ] **Step 7: Commit** — `git add . && git commit -m "feat: control agents, feature ids and /sdlc"`

---

### Task 6: Delivery agents

**Files:**
- Create: `.claude/agents/{requirements-analyst,ux-designer,solution-architect,iot-data-engineer,frontend-developer,backend-developer,qa-engineer,security-reviewer,devops-engineer,docs-release}.md`
- Modify: `.github/workflows/agents-lint.yml` (use `--strict`)

| Agent | model | tools | Output | Must state |
|---|---|---|---|---|
| requirements-analyst | sonnet | Read, Glob, Grep, Write | `requirements.md` | user stories; Given/When/Then criteria; open questions; vendor vs client roles |
| ux-designer | sonnet | Read, Glob, Grep, Write | `design.md` (UX section) | flows for vendor + client; chart choice per metric |
| solution-architect | opus | Read, Glob, Grep, Write | `design.md` (architecture), `docs/sdlc/adr/` | components, data model, API contracts; one ADR per hard-to-reverse decision |
| iot-data-engineer | sonnet | Read, Glob, Grep, Write, Edit, Bash | `design.md` (data section), code | ingestion, time-series storage, alerts; register maps/vendor APIs marked `⚠ needs verification` unless a source is cited |
| frontend-developer | sonnet | Read, Glob, Grep, Write, Edit, Bash | code on `feat/<id>` | TDD: failing test first |
| backend-developer | sonnet | Read, Glob, Grep, Write, Edit, Bash | code on `feat/<id>` | TDD; secrets only via env vars |
| qa-engineer | sonnet | Read, Glob, Grep, Bash, Write | `test-report.md` | runs the suite; maps every acceptance criterion to pass/fail with evidence |
| security-reviewer | opus | Read, Glob, Grep, Bash, Write | `security-review.md` | threat model, OWASP Top 10, authn/authz, device-to-cloud; severity per finding |
| devops-engineer | sonnet | Read, Glob, Grep, Write, Edit, Bash | CI/infra files | only when CI/infra is touched |
| docs-release | haiku | Read, Glob, Grep, Write, Edit | `CHANGELOG.md`, docs | release note links the feature ID |

Every file uses the template sections and the spec §5.1 return format.

- [ ] **Step 1: Write** the 10 files per the table.
- [ ] **Step 2: Lint strict** `python scripts/lint_agents.py --strict` — Expected: exit 0 (14 agents, all tiers match).
- [ ] **Step 3: Switch CI** to `--strict` and run `python -m pytest -q` — Expected: PASS.
- [ ] **Step 4: Commit** — `git add . && git commit -m "feat: delivery agents"`

---

### Task 7: End-to-end dry run (F-001)

**Files:**
- Create (by the team, not by hand): `docs/sdlc/features/F-001-hello-dashboard/*`, ledger rows
- Modify: `docs/sdlc/README.md` — `## Dry run` section with results

- [ ] **Step 1: Launch** `powershell -File scripts/start-sdlc.ps1` and run `/sdlc "Hello dashboard: a client sees a placeholder page with their site name"`.
- [ ] **Step 2: Check gates** — Expected: the orchestrator stops at Gate B (requirements) and Gate C (design) and waits; reject once at Gate B and confirm it revises instead of continuing.
- [ ] **Step 3: Check artifacts** — Expected: `plan.md` lists skipped roles (IoT, devops), `skill-brief.md` names only real skills, branch `feat/F-001-hello-dashboard` exists.
- [ ] **Step 4: Check the ledger** — `python scripts/ledger.py summary F-001-hello-dashboard`. Expected: one row per dispatch, `served_model` filled, `via=omniroute`, no exit-2 rows.
- [ ] **Step 5: Check enforcement** — temporarily set a 1-token budget for one task and confirm the pause plus cheaper-options report (Review Focus 1–4 in practice); restore.
- [ ] **Step 6: PR** — Expected: PR opened on GitHub with the template filled; **do not merge** until the owner reviews (Gate D).
- [ ] **Step 7: Record and commit** — `git add docs/sdlc && git commit -m "docs: dry run results"`
