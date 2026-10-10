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
