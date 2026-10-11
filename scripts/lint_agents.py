"""Lint Claude Code agent files against the DIGI SIDL agent conventions and model policy.

Usage: python scripts/lint_agents.py [--strict] [root]
Exit code 0 = clean, 1 = errors found.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

REQUIRED_SECTIONS = ("## Role", "## Inputs", "## Outputs", "## Rules", "## Return format")
TIER_MODEL = {"cheap": "haiku", "standard": "sonnet", "premium": "opus"}
KNOWN_MODELS = {"haiku", "sonnet", "opus", "inherit"}
POLICY_EXEMPT = {"sdlc-orchestrator"}
KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def _split_frontmatter(text: str) -> tuple[dict | None, str]:
    if not text.startswith("---"):
        return None, text
    parts = text.split("\n---", 1)
    if len(parts) != 2:
        return None, text
    head = parts[0][3:]
    body = parts[1].split("\n", 1)[1] if "\n" in parts[1] else ""
    try:
        data = yaml.safe_load(head) or {}
    except yaml.YAMLError:
        return None, body
    return (data if isinstance(data, dict) else None), body


def lint_agent_file(path: Path) -> list[str]:
    path = Path(path)
    errors: list[str] = []
    fm, body = _split_frontmatter(path.read_text(encoding="utf-8"))
    where = path.name
    if fm is None:
        return [f"{where}: missing or invalid YAML frontmatter"]
    name = fm.get("name")
    if not name:
        errors.append(f"{where}: frontmatter field 'name' is missing")
    elif not KEBAB.match(str(name)):
        errors.append(f"{where}: name '{name}' is not kebab-case")
    elif name != path.stem:
        errors.append(f"{where}: name '{name}' must match filename '{path.stem}'")
    if not str(fm.get("description") or "").strip():
        errors.append(f"{where}: frontmatter field 'description' is missing")
    model = fm.get("model")
    if model is None:
        errors.append(f"{where}: frontmatter field 'model' is missing")
    elif model not in KNOWN_MODELS:
        errors.append(f"{where}: unknown model '{model}' (use one of {sorted(KNOWN_MODELS)})")
    if "tools" in fm and not isinstance(fm["tools"], str):
        errors.append(f"{where}: 'tools' must be a comma-separated string")
    for section in REQUIRED_SECTIONS:
        if not re.search(rf"^{re.escape(section)}\s*$", body, re.MULTILINE):
            errors.append(f"{where}: missing section '{section}'")
    return errors


def _policy_tiers(root: Path) -> dict[str, str]:
    """Return {agent: tier}. Raises ValueError if the policy file is not valid YAML."""
    path = root / "docs" / "sdlc" / "model-policy.yaml"
    if not path.exists():
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise ValueError(f"model-policy.yaml: invalid YAML ({exc.problem}, line {exc.problem_mark.line + 1 if exc.problem_mark else '?'})") from exc
    tiers: dict[str, str] = {}
    for tier, agents in (data.get("agents") or {}).items():
        for agent in agents or []:
            tiers[str(agent)] = str(tier)
    return tiers


def lint_repo(root: Path, strict: bool = False) -> list[str]:
    root = Path(root)
    errors: list[str] = []
    files = sorted((root / ".claude" / "agents").glob("*.md"))
    try:
        tiers = _policy_tiers(root)
    except ValueError as exc:
        errors.append(str(exc))
        tiers = {}
    seen: dict[str, str] = {}
    for f in files:
        errors.extend(lint_agent_file(f))
        fm, _ = _split_frontmatter(f.read_text(encoding="utf-8"))
        if not fm:
            continue
        name, model = fm.get("name"), fm.get("model")
        if name in seen:
            errors.append(f"{f.name}: duplicate agent name '{name}' (also in {seen[name]})")
            continue
        seen[name] = f.name
        if name in POLICY_EXEMPT:
            continue
        tier = tiers.get(name)
        if tier is None:
            errors.append(f"{f.name}: agent '{name}' is not in any tier of model-policy.yaml")
        elif tier in TIER_MODEL and model != TIER_MODEL[tier]:
            errors.append(f"{f.name}: agent '{name}' is in tier {tier}, which expects {TIER_MODEL[tier]} (found {model})")
    if strict:
        for agent in sorted(tiers):
            if agent not in seen:
                errors.append(f"model-policy.yaml: agent '{agent}' has no agent file")
    return errors


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    strict = "--strict" in args
    rest = [a for a in args if a != "--strict"]
    root = Path(rest[0]) if rest else Path(__file__).resolve().parents[1]
    errors = lint_repo(root, strict=strict)
    for e in errors:
        print(e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
