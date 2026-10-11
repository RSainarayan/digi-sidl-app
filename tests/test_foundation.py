import re
import subprocess

from conftest import ROOT
from lint_agents import REQUIRED_SECTIONS

LEDGER_HEADER = "timestamp,feature_id,task,agent,tier,model,served_model,via,budget_tokens,actual_tokens,status,notes"


def test_ledger_header_exact():
    lines = (ROOT / "docs" / "sdlc" / "token-ledger.csv").read_text(encoding="utf-8").splitlines()
    assert lines[0] == LEDGER_HEADER  # rows appended by the team must not fail CI


def test_launch_docs_bypass_execution_policy():
    for f in ("CLAUDE.md", "docs/sdlc/README.md"):
        text = (ROOT / f).read_text(encoding="utf-8")
        assert "-ExecutionPolicy Bypass -File scripts/start-sdlc.ps1" in text


def test_launcher_never_forwards_anthropic_api_key():
    text = (ROOT / "scripts" / "start-sdlc.ps1").read_text(encoding="utf-8")
    assert 'Remove-Item "env:ANTHROPIC_API_KEY"' in text


def test_orchestrator_records_itself_and_handles_rejection():
    text = (ROOT / ".claude" / "agents" / "sdlc-orchestrator.md").read_text(encoding="utf-8")
    assert "scripts/ledger.py record" in text
    assert "mode `record`" not in text
    assert "rejects" in text


def test_template_has_all_sections():
    text = (ROOT / ".claude" / "templates" / "agent-template.md").read_text(encoding="utf-8")
    for section in REQUIRED_SECTIONS:
        assert section in text
    for key in ("name:", "description:", "tools:", "model:"):
        assert key in text


def test_no_secrets_committed():
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    pattern = re.compile(r"sk-[A-Za-z0-9-]{20,}")
    leaks = [f for f in files if (ROOT / f).is_file() and pattern.search((ROOT / f).read_text(encoding="utf-8", errors="ignore"))]
    assert leaks == []



# --- Claude subscription first, Kimi (OmniRoute) as backup ------------------------
import yaml


def _ps1():
    return (ROOT / "scripts" / "start-sdlc.ps1").read_text(encoding="utf-8")


def test_launcher_has_backup_switch_and_claude_default():
    text = _ps1()
    assert "[switch]$Backup" in text
    assert "Mode: Claude subscription" in text
    # Claude mode must clear every gateway/API variable so the subscription login is used
    claude_block = text.split("if (-not $Backup)")[1].split("} else {")[0]
    for name in ("ANTHROPIC_BASE_URL", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_API_KEY",
                 "ANTHROPIC_DEFAULT_HAIKU_MODEL", "ANTHROPIC_DEFAULT_SONNET_MODEL", "ANTHROPIC_DEFAULT_OPUS_MODEL"):
        assert name in claude_block


def test_backup_mode_stops_when_kimi_unavailable():
    text = _ps1()
    assert 'mode -ne "omniroute"' in text
    assert "Kimi backup unavailable" in text


def test_policy_declares_claude_primary_kimi_backup():
    data = yaml.safe_load((ROOT / "docs" / "sdlc" / "model-policy.yaml").read_text(encoding="utf-8"))
    assert data["primary"]["provider"] == "claude-subscription"
    assert data["primary"]["tiers"] == {"cheap": "haiku", "standard": "sonnet", "premium": "opus"}
    assert data["tiers"]["premium"]["model"] == "moonshot/kimi-k3"
    assert not any(m.startswith("anthropic/") for t in data["tiers"].values() for m in [t["model"], *t.get("fallback", [])])


def test_orchestrator_handles_usage_limit_and_resume():
    text = (ROOT / ".claude" / "agents" / "sdlc-orchestrator.md").read_text(encoding="utf-8")
    assert "usage limit" in text
    assert "-Backup" in text
    assert "/sdlc resume" in text
    assert "via=fallback" not in text


def test_orchestrator_records_after_usage_notification():
    text = (ROOT / ".claude" / "agents" / "sdlc-orchestrator.md").read_text(encoding="utf-8")
    assert "scripts/ledger.py parse-usage" in text
    assert ".sdlc-pending.json" in text
    assert "tokens not reported" in text


def test_pending_file_is_gitignored():
    assert ".sdlc-pending.json" in (ROOT / ".gitignore").read_text(encoding="utf-8")


def test_readme_records_c4_passed():
    text = (ROOT / "docs" / "sdlc" / "README.md").read_text(encoding="utf-8")
    c4 = [l for l in text.splitlines() if l.startswith("| C4")][0]
    assert "passed" in c4 and "2026-10-11" in c4


# --- C6: only the skill-router may load skills ------------------------------------
from lint_agents import _split_frontmatter


def _tools(name):
    fm, _ = _split_frontmatter((ROOT / ".claude" / "agents" / f"{name}.md").read_text(encoding="utf-8"))
    return {t.strip() for t in str(fm.get("tools") or "").split(",") if t.strip()}


def test_only_skill_router_has_skill_tool():
    agents = [p.stem for p in (ROOT / ".claude" / "agents").glob("*.md")]
    with_skill = sorted(a for a in agents if a != "sdlc-orchestrator" and "Skill" in _tools(a))
    assert with_skill == ["skill-router"]


def test_skill_router_never_passes_full_skill_text():
    text = (ROOT / ".claude" / "agents" / "skill-router.md").read_text(encoding="utf-8")
    assert "Skill tool only" in text
    assert "never pass full skill text" in text


def test_readme_records_c2_and_c6():
    text = (ROOT / "docs" / "sdlc" / "README.md").read_text(encoding="utf-8")
    rows = {l.split("|")[1].strip()[:2]: l for l in text.splitlines() if l.startswith("| C")}
    assert "2026-10-11" in rows["C2"] and "not loaded" in rows["C2"]
    assert "2026-10-11" in rows["C6"] and "passed" in rows["C6"]
