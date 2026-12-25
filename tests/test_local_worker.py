import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

import local_worker as lw
from ledger import record_dispatch
from policy import load_policy

ROOT = Path(__file__).resolve().parents[1]
LOCAL = {"url": "http://localhost:11434", "model": "digi-sidl-worker:9b", "tiers": ["standard"],
         "context_tokens": 32768, "stop_at_tokens": 28000, "allowed_served_models": ["digi-sidl-worker:9b"]}
P = {"local": LOCAL, "agents": {"standard": ["backend-developer"], "premium": ["solution-architect"]}}


def event(tokens_in, out=10, model="digi-sidl-worker:9b"):
    return json.dumps({"type": "assistant", "message": {
        "model": model, "usage": {"input_tokens": tokens_in, "cache_read_input_tokens": 0, "output_tokens": out}}})


def final(text="status: done", **kw):
    d = {"type": "result", "subtype": "success", "is_error": False, "result": text, "duration_ms": 5000, "num_turns": 2,
         "usage": {"input_tokens": 100, "cache_creation_input_tokens": 5, "cache_read_input_tokens": 900, "output_tokens": 50},
         "modelUsage": {"digi-sidl-worker:9b": {}}, "permission_denials": []}
    d.update(kw)
    return json.dumps(d)


# --- policy -----------------------------------------------------------------------
def test_shipped_policy_sends_standard_tier_to_loopback():
    cfg = load_policy()["local"]
    assert cfg["tiers"] == ["standard"]
    assert cfg["model"] in cfg["allowed_served_models"]
    assert cfg["stop_at_tokens"] < cfg["context_tokens"]
    lw.check_config(load_policy(), "backend-developer")


def test_premium_agent_is_refused():
    with pytest.raises(lw.WorkerError, match="premium"):
        lw.check_config(P, "solution-architect")


@pytest.mark.parametrize("url", ["https://example.com", "http://192.168.1.5:11434", "http://localhost.evil.com", "file:///x",
                                 "http://evil.test\\@127.0.0.1:11434", "http://u@127.0.0.1:11434", "http://localhost:11434/x?y"])
def test_non_loopback_url_is_refused(url):
    with pytest.raises(lw.WorkerError, match="loopback"):
        lw.check_config({**P, "local": {**LOCAL, "url": url}}, "backend-developer")


# --- isolation --------------------------------------------------------------------
def test_env_never_carries_anthropic_credentials():
    env = lw.worker_env(LOCAL, {"PATH": "x", "ANTHROPIC_API_KEY": "real", "ANTHROPIC_AUTH_TOKEN": "real",
                                "CLAUDE_CODE_OAUTH_TOKEN": "real", "OMNIROUTE_KEY": "real"})
    assert "real" not in env.values()
    assert env["ANTHROPIC_BASE_URL"] == LOCAL["url"] and env["PATH"] == "x"
    assert {env[f"ANTHROPIC_DEFAULT_{t}_MODEL"] for t in ("HAIKU", "SONNET", "OPUS")} == {LOCAL["model"]}


@pytest.mark.parametrize("url", ["http://localhost:11434", "http://127.0.0.1:11434/", "http://[::1]:11434"])
def test_loopback_url_is_accepted(url):
    assert lw.check_config({**P, "local": {**LOCAL, "url": url}}, "backend-developer")["url"] == url


def test_env_passes_only_named_variables():
    secrets = {k: "secret" for k in ("AWS_SECRET_ACCESS_KEY", "GITHUB_TOKEN", "OPENAI_API_KEY", "HTTP_PROXY",
                                     "https_proxy", "NODE_OPTIONS", "PYTHONPATH", "PYTEST_ADDOPTS")}
    env = lw.worker_env(LOCAL, {**secrets, "Path": "p", "SYSTEMROOT": "s", "TEMP": "t", "USERPROFILE": "u"})
    assert "secret" not in env.values()
    assert (env["Path"], env["SYSTEMROOT"], env["TEMP"], env["USERPROFILE"]) == ("p", "s", "t", "u")


def allowed(cmd):
    return cmd[cmd.index("--allowedTools") + 1:cmd.index("--max-turns")]


def test_command_limits_writes_and_shell():
    cmd = lw.build_command("claude", LOCAL, ["Read", "Write", "Bash"], ["simulator/", "tests/test_sim_config.py"], "p.txt", 40,
                           ["tests/test_sim_config.py"])
    assert "--bare" in cmd
    assert allowed(cmd) == [
        "Edit(/simulator/**)", "Edit(/tests/test_sim_config.py)", "Bash(python -m pytest -q)",
        "Bash(python -m pytest -q tests/test_sim_config.py)", "Bash(python -m pytest -q -x tests/test_sim_config.py)",
        "Bash(python -m pytest -q -v tests/test_sim_config.py)"]


def test_shell_rules_have_no_wildcard():
    # A wildcard would allow pytest options that overwrite (--junitxml) or delete (--basetemp) files.
    cmd = lw.build_command("claude", LOCAL, ["Bash"], ["docs/a.md"], "p.txt", 40, ["tests/test_a.py"])
    assert not [r for r in allowed(cmd) if r.startswith("Bash") and "*" in r]


@pytest.mark.parametrize("test", ["tests/a b.py", "tests/../x.py", "simulator/cli.py", "tests/", "-p", "tests/x.py --basetemp=.",
                                  "tests/*.py", "tests/x.py\n"])
def test_unsafe_test_paths_are_refused(test):
    with pytest.raises(lw.WorkerError, match="test path"):
        lw.build_command("claude", LOCAL, ["Bash"], ["docs/a.md"], "p.txt", 40, [test])


def test_worker_is_told_the_exact_test_commands():
    note = lw.worker_note(["tests/test_a.py"])
    assert "python -m pytest -q -x tests/test_a.py" in note and "old_string" in note


def test_only_tools_that_bare_mode_provides_are_requested():
    # --bare offers Read, Edit and Bash only (checked 2026-12-24); Edit also creates files.
    cmd = lw.build_command("claude", LOCAL, ["Read", "Glob", "Grep", "Write", "Bash"], ["docs/a.md"], "p.txt", 40)
    assert cmd[cmd.index("--tools") + 1] == "Read,Edit,Bash"


def test_command_without_bash_tool_gets_no_shell():
    cmd = lw.build_command("claude", LOCAL, ["Read", "Write"], ["docs/a.md"], "p.txt", 40)
    assert not any("Bash" in c for c in cmd)


@pytest.mark.parametrize("path", ["../x", "C:/x", "/etc/x", "a/../../x", "", ".", "a*b", "a)b"])
def test_unsafe_write_paths_are_refused(path):
    with pytest.raises(lw.WorkerError, match="write path"):
        lw.write_rule(path)


@pytest.mark.parametrize("path", [
    ".git/hooks/", ".git/config", ".GIT/hooks/", ".claude/", ".claude/agents/x.md", "CLAUDE.md", "claude.md", "./CLAUDE.md",
    "scripts/", "scripts/local_worker.py", "scripts/policy.py", "scripts/lint_agents.py", "docs/", "docs/sdlc/model-policy.yaml",
    "CLAUDE.md.", ".git./hooks/"])
def test_files_that_control_the_worker_are_refused(path):
    with pytest.raises(lw.WorkerError, match="write path"):
        lw.write_rule(path)


@pytest.mark.parametrize("path", ["simulator/", "scripts/new_tool.py", "docs/sdlc/features/F-1/a.md", ".github/workflows/x.yml"])
def test_ordinary_write_paths_are_allowed(path):
    assert lw.write_rule(path).startswith("Edit(/" + path.rstrip("/"))


def test_link_leaving_the_repo_is_refused(tmp_path, monkeypatch):
    repo, outside = tmp_path / "repo", tmp_path / "outside"
    repo.mkdir(), outside.mkdir()
    if sys.platform == "win32":  # a junction needs no special rights
        subprocess.run(["cmd", "/c", "mklink", "/J", str(repo / "link"), str(outside)], check=True, capture_output=True)
    else:
        (repo / "link").symlink_to(outside)
    monkeypatch.setattr(lw, "ROOT", repo)
    with pytest.raises(lw.WorkerError, match="write path"):
        lw.write_rule("link/")


# --- reading the run --------------------------------------------------------------
def test_done_run_reports_ledger_fields():
    out = lw.read_stream([event(1000), final()], LOCAL, stop=lambda: None)
    assert out["status"] == "done" and out["served_model"] == "digi-sidl-worker:9b"
    assert out["actual_tokens"] == 155 and out["cache_read_tokens"] == 900 and out["peak_context"] == 1010


@pytest.mark.parametrize("text,status", [("status: partial", "partial"), ("**status:** blocked", "blocked"),
                                         ("all good", "partial"), ("status: done | blocked | partial", "partial")])
def test_status_comes_from_the_reply_and_defaults_to_partial(text, status):
    assert lw.read_stream([final(text)], LOCAL, stop=lambda: None)["status"] == status


def test_stops_before_context_overflows():
    stopped = []
    out = lw.read_stream([event(1000), event(28000), final()], LOCAL, stop=lambda: stopped.append(1))
    assert stopped == [1] and out["status"] == "partial" and "context" in out["reason"]
    assert out["actual_tokens"] == 29020


def test_error_or_missing_result_is_failed():
    assert lw.read_stream([final(is_error=True)], LOCAL, stop=lambda: None)["status"] == "failed"
    assert lw.read_stream(["not json", ""], LOCAL, stop=lambda: None)["status"] == "failed"


# --- ledger -----------------------------------------------------------------------
def _row(**kw):
    r = dict(timestamp="2026-12-24T12:00:00+11:00", feature_id="F-009-x", task="t", agent="backend-developer",
             tier="standard", model="digi-sidl-worker:9b", served_model="digi-sidl-worker:9b", via="ollama",
             budget_tokens=100, actual_tokens=10, status="done", notes="")
    r.update(kw)
    return r


def test_ledger_accepts_ollama_and_checks_served_model(tmp_path):
    assert record_dispatch(tmp_path / "l.csv", P, _row()) == 0
    assert record_dispatch(tmp_path / "l.csv", P, _row(served_model="other")) == 4
    assert record_dispatch(tmp_path / "l.csv", P, _row(served_model="")) == 4


def test_orchestrator_documents_the_local_worker():
    text = (ROOT / ".claude" / "agents" / "sdlc-orchestrator.md").read_text(encoding="utf-8")
    assert "scripts/local_worker.py" in text and "via=ollama" in text


# --- the process itself -----------------------------------------------------------
def test_report_survives_a_child_that_outlives_the_worker(tmp_path, monkeypatch):
    # Regression: on Windows such a child kept err.txt open, clean-up failed and the report was lost.
    fake = tmp_path / "fake.py"
    fake.write_text("import subprocess, sys\n"
                    "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(2)'], stdout=subprocess.DEVNULL)\n"
                    f"print({final()!r}, flush=True)\n", encoding="utf-8")
    brief = tmp_path / "brief.md"
    brief.write_text("x", encoding="utf-8")
    monkeypatch.setattr(lw, "find_claude", lambda: "claude")  # CI has no Claude Code
    monkeypatch.setattr(lw, "build_command", lambda *a: [sys.executable, str(fake)])
    out = lw.run("backend-developer", brief, ["docs/a.md"], timeout=30, max_turns=1)
    assert out["status"] == "done" and out["actual_tokens"] == 155
