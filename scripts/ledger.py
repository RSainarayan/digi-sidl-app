"""Validated token-ledger writes for the DIGI SIDL agent team.

CLI (ledger defaults to docs/sdlc/token-ledger.csv, override with --ledger PATH;
     policy defaults to docs/sdlc/model-policy.yaml, override with --policy PATH):
  ledger.py record --json-file F | --json '<row>'
        -> 0 ok, 2 invalid (nothing written), 3 over budget, 4 served model not allowed (rows are written for 3/4)
  ledger.py append  --json-file F | --json '<row>'  -> same, without the served-model check
  ledger.py summary <feature_id>    -> JSON {"by_agent", "by_model", "total"}
  ledger.py parse-usage "<text containing one <usage>...</usage> block>"
        -> JSON {"subagent_tokens", "tool_uses", "duration_ms"}; exit 2 if absent or ambiguous
  usage errors exit 64
"""
from __future__ import annotations

import csv
import io
import json
import re
import sys
from pathlib import Path

DEFAULT_LEDGER = Path(__file__).resolve().parents[1] / "docs" / "sdlc" / "token-ledger.csv"
COLUMNS = ("timestamp", "feature_id", "task", "agent", "tier", "model", "served_model",
           "via", "budget_tokens", "actual_tokens", "status", "notes")
VIA = {"omniroute", "claude", "ollama"}  # Claude subscription direct; Kimi backup; local Ollama worker
STATUS = {"done", "blocked", "partial", "failed"}
TIERS = {"cheap", "standard", "premium"}
REQUIRED_NONEMPTY = ("timestamp", "feature_id", "task", "agent", "tier", "model")
EXIT_INVALID, EXIT_OVER_BUDGET, EXIT_NOT_ALLOWED, EXIT_USAGE = 2, 3, 4, 64


def _validate(row: dict) -> dict:
    missing = [c for c in COLUMNS if c not in row]
    extra = [k for k in row if k not in COLUMNS]
    if missing:
        raise ValueError(f"missing column(s): {', '.join(missing)}")
    if extra:
        raise ValueError(f"unknown column(s): {', '.join(extra)}")
    clean = {c: "" if row[c] is None else str(row[c]).strip() for c in COLUMNS}
    for c in REQUIRED_NONEMPTY:
        if not clean[c]:
            raise ValueError(f"{c} must not be empty")
    if clean["via"] not in VIA:
        raise ValueError(f"via must be one of {sorted(VIA)}, got '{clean['via']}'")
    if clean["status"] not in STATUS:
        raise ValueError(f"status must be one of {sorted(STATUS)}, got '{clean['status']}'")
    if clean["tier"] not in TIERS:
        raise ValueError(f"tier must be one of {sorted(TIERS)}, got '{clean['tier']}'")
    for c in ("budget_tokens", "actual_tokens"):
        if not clean[c].isdigit():
            raise ValueError(f"{c} must be a non-negative integer, got '{clean[c]}'")
    return clean


def append_row(path: Path, row: dict) -> None:
    clean = _validate(row)  # validate fully before touching the file
    path = Path(path)
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    prefix = ""
    if not existing.strip():
        writer.writerow(COLUMNS)
        existing = ""
    elif not existing.endswith("\n"):
        prefix = "\n"
    writer.writerow([clean[c] for c in COLUMNS])
    mode = "a" if existing else "w"
    with path.open(mode, encoding="utf-8", newline="") as fh:
        fh.write(prefix + buf.getvalue())


def over_budget(row: dict) -> bool:
    return int(row["actual_tokens"]) > int(row["budget_tokens"])


def feature_summary(path: Path, feature_id: str) -> dict:
    by_agent: dict[str, int] = {}
    by_model: dict[str, int] = {}
    with Path(path).open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("feature_id") != feature_id:
                continue
            n = int(r["actual_tokens"])
            by_agent[r["agent"]] = by_agent.get(r["agent"], 0) + n
            model = r.get("served_model") or r["model"]
            by_model[model] = by_model.get(model, 0) + n
    return {"by_agent": by_agent, "by_model": by_model, "total": sum(by_agent.values())}


_USAGE_RE = re.compile(r"<usage>(.*?)</usage>", re.DOTALL)


def parse_usage(text: str) -> dict:
    """Extract token usage from a Claude Code task-completion notification.

    The notification carries e.g. <usage><subagent_tokens>6450</subagent_tokens><tool_uses>1</tool_uses>
    <duration_ms>1689</duration_ms></usage>. Raises ValueError if there is no block, more than one,
    or no subagent_tokens.
    """
    blocks = _USAGE_RE.findall(text or "")
    if not blocks:
        raise ValueError("no <usage> block found")
    if len(blocks) > 1:
        raise ValueError("more than one <usage> block - pass one notification at a time")
    out = {}
    for field in ("subagent_tokens", "tool_uses", "duration_ms"):
        m = re.search(rf"<{field}>\s*(\d+)\s*</{field}>", blocks[0])
        if m:
            out[field] = int(m.group(1))
    if "subagent_tokens" not in out:
        raise ValueError("<usage> block has no subagent_tokens")
    return out


def record_dispatch(path: Path, policy: dict, row: dict) -> int:
    """Append a dispatch row, then apply the stop rules. Precedence: invalid > not allowed > over budget."""
    from policy import is_served_model_allowed

    if not isinstance(row, dict):
        return EXIT_INVALID
    try:
        append_row(path, row)
    except ValueError as exc:
        print(f"INVALID: {exc}")
        return EXIT_INVALID
    if str(row.get("via")) == "omniroute" and not is_served_model_allowed(policy, str(row.get("served_model") or "")):
        print(f"NOT_ALLOWED: served model '{row.get('served_model')}' is not in allowed_served_models")
        return EXIT_NOT_ALLOWED
    if str(row.get("via")) == "ollama" and row.get("served_model") not in (policy.get("local") or {}).get("allowed_served_models", []):
        print(f"NOT_ALLOWED: served model '{row.get('served_model')}' is not in local.allowed_served_models")
        return EXIT_NOT_ALLOWED
    if over_budget(row):
        print(f"OVER_BUDGET: {row['agent']} used {row['actual_tokens']} of {row['budget_tokens']}")
        return EXIT_OVER_BUDGET
    print("ok")
    return 0


def _take_option(args: list[str], name: str) -> str | None:
    if name in args:
        i = args.index(name)
        if i + 1 >= len(args):
            raise IndexError(name)
        value = args[i + 1]
        del args[i:i + 2]
        return value
    return None


def main(argv: list[str] | None = None) -> int:
    from policy import DEFAULT_POLICY, load_policy

    args = list(sys.argv[1:] if argv is None else argv)
    try:
        ledger_opt = _take_option(args, "--ledger")
        policy_opt = _take_option(args, "--policy")
        json_file = _take_option(args, "--json-file")
        json_text = _take_option(args, "--json")
    except IndexError as exc:
        print(f"usage: missing value for {exc}")
        return EXIT_USAGE
    path = Path(ledger_opt) if ledger_opt else DEFAULT_LEDGER
    cmd = args[0] if args else ""
    if cmd in ("record", "append") and (json_file or json_text):
        try:
            raw = Path(json_file).read_text(encoding="utf-8-sig") if json_file else json_text
            row = json.loads(raw)
        except (OSError, ValueError) as exc:
            print(f"INVALID: {exc}")
            return EXIT_INVALID
        if not isinstance(row, dict):
            print("INVALID: row must be a JSON object")
            return EXIT_INVALID
        if cmd == "record":
            return record_dispatch(path, load_policy(Path(policy_opt) if policy_opt else DEFAULT_POLICY), row)
        try:
            append_row(path, row)
        except ValueError as exc:
            print(f"INVALID: {exc}")
            return EXIT_INVALID
        if over_budget(row):
            print(f"OVER_BUDGET: {row['agent']} used {row['actual_tokens']} of {row['budget_tokens']}")
            return EXIT_OVER_BUDGET
        print("ok")
        return 0
    if cmd == "parse-usage" and len(args) >= 2:
        try:
            print(json.dumps(parse_usage(" ".join(args[1:]))))
        except ValueError as exc:
            print(f"INVALID: {exc}")
            return EXIT_INVALID
        return 0
    if cmd == "summary" and len(args) >= 2:
        print(json.dumps(feature_summary(path, args[1]), indent=2))
        return 0
    print(__doc__)
    return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main())
