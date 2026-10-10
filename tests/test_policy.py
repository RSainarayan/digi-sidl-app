from conftest import ROOT

import policy
from policy import (candidates, candidates_for_agent, is_served_model_allowed, launch_env,
                    load_policy, pick_model, tier_for_agent)

FIXTURE = ROOT / "tests" / "fixtures" / "model-policy.yaml"
P = load_policy(FIXTURE)
BASE = "http://localhost:20128"


def test_tier_for_agent():
    assert tier_for_agent(P, "qa-engineer") == "standard"
    assert tier_for_agent(P, "security-reviewer") == "premium"
    assert tier_for_agent(P, "docs-release") == "cheap"


def test_candidates_premium():
    assert candidates(P, "premium") == ["anthropic/claude-opus", "moonshot/kimi-k3"]


def test_escalation_after_two_failures():
    assert candidates_for_agent(P, "qa-engineer", failures=1) == candidates(P, "standard")
    assert candidates_for_agent(P, "qa-engineer", failures=2) == candidates(P, "premium")
    assert candidates_for_agent(P, "security-reviewer", failures=5) == candidates(P, "premium")


def test_pick_model_first_ok():
    assert pick_model(candidates(P, "premium"), lambda m: m == "moonshot/kimi-k3") == "moonshot/kimi-k3"


def test_pick_model_none():
    assert pick_model(candidates(P, "premium"), lambda m: False) is None


def test_served_model_allowed():
    assert is_served_model_allowed(P, "kimi-k3")
    assert is_served_model_allowed(P, "moonshot/kimi-k3")
    assert is_served_model_allowed(P, "kimi-k2.7-code")


def test_served_model_not_allowed():
    assert not is_served_model_allowed(P, "big-pickle")
    assert not is_served_model_allowed(P, "")
    assert policy.main(["--policy", str(FIXTURE), "check-served", "big-pickle"]) == 4
    assert policy.main(["--policy", str(FIXTURE), "check-served", "kimi-k3"]) == 0


def test_launch_env_maps_tiers():
    out = launch_env(P, lambda m: True, BASE)
    assert out["mode"] == "omniroute"
    assert out["env"] == {
        "ANTHROPIC_BASE_URL": BASE,
        "ANTHROPIC_DEFAULT_HAIKU_MODEL": "moonshot/kimi-k2.7-code",
        "ANTHROPIC_DEFAULT_SONNET_MODEL": "moonshot/kimi-k2.7-code",
        "ANTHROPIC_DEFAULT_OPUS_MODEL": "anthropic/claude-opus",
    }
    assert out["chosen"]["premium"] == "anthropic/claude-opus"


def test_launch_env_premium_falls_back():
    out = launch_env(P, lambda m: m != "anthropic/claude-opus", BASE)
    assert out["env"]["ANTHROPIC_DEFAULT_OPUS_MODEL"] == "moonshot/kimi-k3"


def test_launch_env_all_down_is_fallback():
    out = launch_env(P, lambda m: False, BASE)
    assert out["mode"] == "fallback"
    assert out["env"] == {}


def test_launch_env_never_contains_key():
    out = launch_env(P, lambda m: True, BASE)
    assert "ANTHROPIC_AUTH_TOKEN" not in out["env"]
    assert "ANTHROPIC_API_KEY" not in out["env"]


def test_probe_called_once_per_model():
    calls = []
    launch_env(P, lambda m: calls.append(m) or True, BASE)
    assert len(calls) == len(set(calls))


def test_launch_env_excludes_combos():
    out = launch_env(P, lambda m: m.startswith("auto/"), BASE)
    assert out["mode"] == "fallback"


def test_launch_env_borrows_neighbour_tier():
    out = launch_env(P, lambda m: m == "moonshot/kimi-k3", BASE)
    assert out["chosen"] == {"cheap": "moonshot/kimi-k3", "standard": "moonshot/kimi-k3", "premium": "moonshot/kimi-k3"}
    assert out["env"]["ANTHROPIC_DEFAULT_HAIKU_MODEL"] == "moonshot/kimi-k3"
