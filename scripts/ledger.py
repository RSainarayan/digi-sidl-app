"""Validated token-ledger writes for the DIGI SIDL agent team.

CLI (ledger defaults to docs/sdlc/token-ledger.csv; override with --ledger PATH):
  ledger.py append --json '<row>'   -> exit 0 ok, 2 invalid (nothing written), 3 over budget (row written)
  ledger.py summary <feature_id>    -> JSON {"by_agent", "by_model", "total"}
"""
from __future__ import annotations

import csv
import io
import json
import sys
from pathlib import Path

DEFAULT_LEDGER = Path(__file__).resolve().parents[1] / "docs" / "sdlc" / "token-ledger.csv"
COLUMNS = ("timestamp", "feature_id", "task", "agent", "tier", "model", "served_model",
           "via", "budget_tokens", "actual_tokens", "status", "notes")
VIA = {"omniroute", "fallback"}
STATUS = {"done", "blocked", "partial", "failed"}
TIERS = {"cheap", "standard", "premium"}
REQUIRED_NONEMPTY = ("timestamp", "feature_id", "task", "agent", "tier", "model")
EXIT_INVALID, EXIT_OVER_BUDGET = 2, 3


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


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    path = DEFAULT_LEDGER
    if "--ledger" in args:
        i = args.index("--ledger")
        path = Path(args[i + 1])
        del args[i:i + 2]
    if args[:1] == ["append"] and "--json" in args:
        try:
            row = json.loads(args[args.index("--json") + 1])
            append_row(path, row)
        except (ValueError, IndexError) as exc:
            print(f"INVALID: {exc}")
            return EXIT_INVALID
        if over_budget(row):
            print(f"OVER_BUDGET: {row['agent']} used {row['actual_tokens']} of {row['budget_tokens']}")
            return EXIT_OVER_BUDGET
        print("ok")
        return 0
    if args[:1] == ["summary"] and len(args) >= 2:
        print(json.dumps(feature_summary(path, args[1]), indent=2))
        return 0
    print(__doc__)
    return EXIT_INVALID


if __name__ == "__main__":
    sys.exit(main())
