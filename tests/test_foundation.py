import re
import subprocess

from conftest import ROOT
from lint_agents import REQUIRED_SECTIONS

LEDGER_HEADER = "timestamp,feature_id,task,agent,tier,model,served_model,via,budget_tokens,actual_tokens,status,notes"


def test_ledger_header_exact():
    lines = (ROOT / "docs" / "sdlc" / "token-ledger.csv").read_text(encoding="utf-8").splitlines()
    assert lines == [LEDGER_HEADER]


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
