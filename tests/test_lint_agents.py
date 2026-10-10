from pathlib import Path

import lint_agents
from lint_agents import lint_agent_file, lint_repo, main

POLICY = """
agents:
  cheap: [docs-release]
  standard: [qa-engineer]
  premium: [security-reviewer]
"""

BODY = "\n## Role\nx\n## Inputs\nx\n## Outputs\nx\n## Rules\nx\n## Return format\nx\n"


def agent_text(name, model="sonnet", body=BODY, extra=""):
    return f"---\nname: {name}\ndescription: does {name} work\nmodel: {model}\ntools: Read, Write\n{extra}---\n{body}"


def make_repo(tmp_path: Path, agents: dict, policy: str = POLICY) -> Path:
    adir = tmp_path / ".claude" / "agents"
    adir.mkdir(parents=True)
    for fname, text in agents.items():
        (adir / f"{fname}.md").write_text(text, encoding="utf-8")
    pdir = tmp_path / "docs" / "sdlc"
    pdir.mkdir(parents=True)
    (pdir / "model-policy.yaml").write_text(policy, encoding="utf-8")
    return tmp_path


def write_agent(tmp_path, fname, text):
    p = tmp_path / f"{fname}.md"
    p.write_text(text, encoding="utf-8")
    return p


def test_valid_agent_passes(tmp_path):
    assert lint_agent_file(write_agent(tmp_path, "qa-engineer", agent_text("qa-engineer"))) == []


def test_missing_model(tmp_path):
    text = "---\nname: qa-engineer\ndescription: d\n---\n" + BODY
    errs = lint_agent_file(write_agent(tmp_path, "qa-engineer", text))
    assert len(errs) == 1 and "model" in errs[0]


def test_unknown_model(tmp_path):
    errs = lint_agent_file(write_agent(tmp_path, "qa-engineer", agent_text("qa-engineer", model="gpt")))
    assert any("unknown model 'gpt'" in e for e in errs)


def test_name_must_match_filename(tmp_path):
    errs = lint_agent_file(write_agent(tmp_path, "qa-engineer", agent_text("qa")))
    assert any("qa-engineer" in e for e in errs)


def test_missing_section(tmp_path):
    body = BODY.replace("## Rules\nx\n", "")
    errs = lint_agent_file(write_agent(tmp_path, "qa-engineer", agent_text("qa-engineer", body=body)))
    assert any("## Rules" in e for e in errs)


def test_duplicate_names(tmp_path):
    root = make_repo(tmp_path, {
        "qa-engineer": agent_text("qa-engineer"),
        "qa-engineer-copy": agent_text("qa-engineer"),
    })
    assert any("duplicate" in e for e in lint_repo(root))


def test_policy_tier_mismatch(tmp_path):
    root = make_repo(tmp_path, {"security-reviewer": agent_text("security-reviewer", model="sonnet")})
    errs = lint_repo(root)
    assert any("security-reviewer" in e and "expects opus" in e for e in errs)


def test_agent_not_in_policy(tmp_path):
    root = make_repo(tmp_path, {"ghost-agent": agent_text("ghost-agent")})
    assert any("not in any tier" in e for e in lint_repo(root))


def test_orchestrator_exempt_from_policy(tmp_path):
    root = make_repo(tmp_path, {"sdlc-orchestrator": agent_text("sdlc-orchestrator", model="inherit")})
    assert lint_repo(root) == []


def test_missing_file_only_strict(tmp_path):
    root = make_repo(tmp_path, {"qa-engineer": agent_text("qa-engineer")})
    assert lint_repo(root) == []
    assert any("no agent file" in e for e in lint_repo(root, strict=True))


def test_templates_ignored(tmp_path):
    root = make_repo(tmp_path, {"qa-engineer": agent_text("qa-engineer")})
    tdir = root / ".claude" / "templates"
    tdir.mkdir()
    (tdir / "agent-template.md").write_text("broken", encoding="utf-8")
    assert lint_repo(root) == []


def test_main_exit_codes(tmp_path):
    good = make_repo(tmp_path / "good", {"qa-engineer": agent_text("qa-engineer")})
    bad = make_repo(tmp_path / "bad", {"qa-engineer": agent_text("qa-engineer", model="gpt")})
    assert main([str(good)]) == 0
    assert main([str(bad)]) == 1


def test_constants():
    assert lint_agents.REQUIRED_SECTIONS == ("## Role", "## Inputs", "## Outputs", "## Rules", "## Return format")
    assert lint_agents.TIER_MODEL == {"cheap": "haiku", "standard": "sonnet", "premium": "opus"}


def test_invalid_policy_reported_not_crash(tmp_path):
    root = make_repo(tmp_path, {"qa-engineer": agent_text("qa-engineer")},
                     policy="agents:\n  standard: [qa-engineer]\nnote: a (b: c)\n")
    errs = lint_repo(root)
    assert any("model-policy.yaml" in e and "invalid YAML" in e for e in errs)


def test_real_policy_parses():
    import yaml
    from conftest import ROOT
    data = yaml.safe_load((ROOT / "docs" / "sdlc" / "model-policy.yaml").read_text(encoding="utf-8"))
    assert set(data["agents"]) == {"cheap", "standard", "premium"}
