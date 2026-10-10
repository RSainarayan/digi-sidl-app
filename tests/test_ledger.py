import json

import pytest

import ledger
from ledger import COLUMNS, append_row, feature_summary, over_budget


def row(**kw):
    r = {
        "timestamp": "2026-10-10T12:00:00+11:00", "feature_id": "F-001-hello", "task": "requirements",
        "agent": "requirements-analyst", "tier": "standard", "model": "moonshot/kimi-k2.7-code",
        "served_model": "kimi-k2.7-code", "via": "omniroute", "budget_tokens": 60000,
        "actual_tokens": 12000, "status": "done", "notes": "",
    }
    r.update(kw)
    return r


def test_columns_exact():
    assert COLUMNS == ("timestamp", "feature_id", "task", "agent", "tier", "model", "served_model",
                       "via", "budget_tokens", "actual_tokens", "status", "notes")


def test_append_creates_header_and_row(tmp_path):
    p = tmp_path / "ledger.csv"
    append_row(p, row())
    lines = p.read_text(encoding="utf-8").splitlines()
    assert lines[0] == ",".join(COLUMNS)
    assert len(lines) == 2 and "requirements-analyst" in lines[1]


def test_append_to_header_only_file(tmp_path):
    p = tmp_path / "ledger.csv"
    p.write_text(",".join(COLUMNS) + "\n", encoding="utf-8")
    append_row(p, row())
    assert len(p.read_text(encoding="utf-8").splitlines()) == 2


def test_append_rejects_missing_column(tmp_path):
    r = row(); del r["via"]
    with pytest.raises(ValueError, match="via"):
        append_row(tmp_path / "l.csv", r)


def test_append_rejects_extra_column(tmp_path):
    with pytest.raises(ValueError, match="cost"):
        append_row(tmp_path / "l.csv", row(cost="1"))


def test_append_rejects_bad_via(tmp_path):
    with pytest.raises(ValueError, match="via"):
        append_row(tmp_path / "l.csv", row(via="proxy"))


def test_append_rejects_non_int_tokens(tmp_path):
    with pytest.raises(ValueError, match="actual_tokens"):
        append_row(tmp_path / "l.csv", row(actual_tokens="12k"))


def test_failed_append_leaves_file_unchanged(tmp_path):
    p = tmp_path / "l.csv"
    append_row(p, row())
    before = p.read_bytes()
    with pytest.raises(ValueError):
        append_row(p, row(status="maybe"))
    assert p.read_bytes() == before


def test_over_budget():
    assert over_budget(row(actual_tokens=60001))
    assert not over_budget(row(actual_tokens=60000))


def test_cli_over_budget_exit_3_and_written(tmp_path):
    p = tmp_path / "l.csv"
    code = ledger.main(["--ledger", str(p), "append", "--json", json.dumps(row(actual_tokens=70000))])
    assert code == 3
    assert len(p.read_text(encoding="utf-8").splitlines()) == 2


def test_cli_invalid_exit_2(tmp_path):
    assert ledger.main(["--ledger", str(tmp_path / "l.csv"), "append", "--json", json.dumps(row(via="x"))]) == 2


def test_feature_summary_totals(tmp_path):
    p = tmp_path / "l.csv"
    append_row(p, row(actual_tokens=100))
    append_row(p, row(agent="qa-engineer", actual_tokens=50, served_model="kimi-k3"))
    append_row(p, row(feature_id="F-002-other", actual_tokens=999))
    s = feature_summary(p, "F-001-hello")
    assert s == {"by_agent": {"requirements-analyst": 100, "qa-engineer": 50},
                 "by_model": {"kimi-k2.7-code": 100, "kimi-k3": 50}, "total": 150}
