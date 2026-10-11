"""Model policy helpers for the DIGI SIDL agent team.

CLI (policy file defaults to docs/sdlc/model-policy.yaml; override with --policy PATH):
  policy.py resolve <agent> [--failures N]   -> JSON {"tier", "candidates"}
  policy.py check-served <model-name>        -> exit 0 allowed, 4 not allowed
  policy.py launch-env                       -> JSON from launch_env() using OMNIROUTE_URL / OMNIROUTE_KEY
                                                (exit 5 if OmniRoute rejects the key)
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable

import yaml

DEFAULT_POLICY = Path(__file__).resolve().parents[1] / "docs" / "sdlc" / "model-policy.yaml"
TIER_ORDER = ("cheap", "standard", "premium")
TIER_ENV = {
    "cheap": "ANTHROPIC_DEFAULT_HAIKU_MODEL",
    "standard": "ANTHROPIC_DEFAULT_SONNET_MODEL",
    "premium": "ANTHROPIC_DEFAULT_OPUS_MODEL",
}
EXIT_NOT_ALLOWED = 4
EXIT_AUTH = 5


class AuthError(Exception):
    """OmniRoute rejected OMNIROUTE_KEY (HTTP 401)."""


def load_policy(path: Path = DEFAULT_POLICY) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}


def tier_for_agent(policy: dict, agent: str) -> str:
    for tier, agents in (policy.get("agents") or {}).items():
        if agent in (agents or []):
            return tier
    raise KeyError(f"agent '{agent}' is not in any tier")


def candidates(policy: dict, tier: str) -> list[str]:
    spec = policy["tiers"][tier]
    return [spec["model"], *(spec.get("fallback") or [])]


def candidates_for_agent(policy: dict, agent: str, failures: int = 0) -> list[str]:
    tier = tier_for_agent(policy, agent)
    if failures >= 2:
        tier = TIER_ORDER[min(TIER_ORDER.index(tier) + 1, len(TIER_ORDER) - 1)]
    return candidates(policy, tier)


def is_served_model_allowed(policy: dict, served: str) -> bool:
    name = (served or "").strip().rsplit("/", 1)[-1]
    return bool(name) and name in set(policy.get("allowed_served_models") or [])


def is_combo(model: str) -> bool:
    return model.startswith("auto/")


def pick_model(cands: list[str], probe: Callable[[str], bool]) -> str | None:
    for model in cands:
        if probe(model):
            return model
    return None


def _short(model: str) -> str:
    return model.rsplit("/", 1)[-1]


def launch_env(policy: dict, probe: Callable[[str], bool], base_url: str) -> dict:
    """Map Claude Code's tiers to pinned, allowlisted models that answer.

    Combos are never mapped (their served model can't be verified per call inside Claude Code).
    Models not in allowed_served_models are skipped with a warning. A tier with nothing available
    borrows a cheaper tier's model; borrowing a more expensive one sets needs_confirmation.
    Raises AuthError if the probe reports the key was rejected.
    """
    cache: dict[str, bool] = {}
    warnings: list[str] = []
    allowed = set(policy.get("allowed_served_models") or [])

    def cached(model: str) -> bool:
        if model not in cache:
            cache[model] = bool(probe(model))
        return cache[model]

    chosen: dict[str, str | None] = {}
    for tier in TIER_ORDER:
        usable = []
        for model in candidates(policy, tier):
            if is_combo(model):
                continue
            if _short(model) not in allowed:
                warnings.append(f"{tier}: skipped {model} - '{_short(model)}' is not in allowed_served_models")
                continue
            usable.append(model)
        chosen[tier] = pick_model(usable, cached)
        primary = candidates(policy, tier)[0]
        if chosen[tier] and chosen[tier] != primary:
            warnings.append(f"{tier}: using {chosen[tier]} instead of {primary}")

    needs_confirmation = False
    for i, tier in enumerate(TIER_ORDER):
        if chosen[tier] is not None:
            continue
        cheaper = [t for t in reversed(TIER_ORDER[:i]) if chosen[t]]
        dearer = [t for t in TIER_ORDER[i + 1:] if chosen[t]]
        if cheaper:
            chosen[tier] = chosen[cheaper[0]]
            warnings.append(f"{tier}: nothing available, borrowing {chosen[tier]} from cheaper tier {cheaper[0]}")
        elif dearer:
            chosen[tier] = chosen[dearer[0]]
            needs_confirmation = True
            warnings.append(f"{tier}: nothing available, borrowing {chosen[tier]} from MORE EXPENSIVE tier {dearer[0]}")

    if not any(chosen.values()):
        return {"mode": "unavailable", "env": {}, "chosen": chosen, "warnings": warnings, "needs_confirmation": False}
    env = {"ANTHROPIC_BASE_URL": base_url}
    for tier, model in chosen.items():
        if model:
            env[TIER_ENV[tier]] = model
    return {"mode": "omniroute", "env": env, "chosen": chosen, "warnings": warnings,
            "needs_confirmation": needs_confirmation}


def http_probe(base_url: str, key: str, model: str, timeout: int = 20) -> bool:
    body = json.dumps({"model": model, "max_tokens": 1,
                       "messages": [{"role": "user", "content": "Reply with OK"}]}).encode()
    req = urllib.request.Request(f"{base_url.rstrip('/')}/v1/chat/completions", data=body, method="POST",
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status == 200 and bool(json.loads(resp.read() or b"{}").get("choices"))
    except urllib.error.HTTPError as exc:
        if exc.code == 401:
            raise AuthError("OmniRoute rejected OMNIROUTE_KEY (401)") from exc
        return False
    except (urllib.error.URLError, OSError, ValueError):
        return False


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    path = DEFAULT_POLICY
    if "--policy" in args:
        i = args.index("--policy")
        path = Path(args[i + 1])
        del args[i:i + 2]
    pol = load_policy(path)
    cmd = args[0] if args else ""
    if cmd == "resolve" and len(args) >= 2:
        failures = int(args[args.index("--failures") + 1]) if "--failures" in args else 0
        tier = tier_for_agent(pol, args[1])
        if failures >= 2:
            tier = TIER_ORDER[min(TIER_ORDER.index(tier) + 1, len(TIER_ORDER) - 1)]
        print(json.dumps({"tier": tier, "candidates": candidates_for_agent(pol, args[1], failures)}))
        return 0
    if cmd == "check-served" and len(args) >= 2:
        ok = is_served_model_allowed(pol, args[1])
        print("allowed" if ok else f"NOT ALLOWED: {args[1]}")
        return 0 if ok else EXIT_NOT_ALLOWED
    if cmd == "launch-env":
        url, key = os.environ.get("OMNIROUTE_URL", ""), os.environ.get("OMNIROUTE_KEY", "")
        if not url or not key:
            print(json.dumps({"mode": "unavailable", "env": {}, "chosen": {}, "reason": "OMNIROUTE_URL/OMNIROUTE_KEY not set"}))
            return 0
        try:
            print(json.dumps(launch_env(pol, lambda m: http_probe(url, key, m), url)))
        except AuthError as exc:
            print(json.dumps({"mode": "auth_error", "env": {}, "reason": str(exc)}))
            return EXIT_AUTH
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
