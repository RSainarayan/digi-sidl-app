"""Step 9. cli.py must use these exact imports, so that tests can replace the names on simulator.cli:
    from simulator.clock import SystemClock, start_stdin_trigger   # clock = SystemClock(); start_stdin_trigger(clock)
    from simulator.runner import run
    from simulator.sender import TcpSender                         # TcpSender(config.host, config.port)
"today" for commissioning_date is taken from clock.now() + utc_offset_minutes * 60, never from date.today()."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tomllib
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

import simulator.cli as cli
import simulator.encoder
from sim_decoder import Decoder
from sim_helpers import LocalListener
from simulator.config import load_config
from simulator.encoder import encode_simple_v1
from simulator.model import generate_sample
from simulator.register_map import load_register_map

REPO = Path(__file__).resolve().parents[1]
MAP = (REPO / "simulator" / "register_map.toml").read_text(encoding="utf-8")
NOW = int(datetime(2026, 6, 30, 12, tzinfo=timezone.utc).timestamp())
ISO = "2026-06-30T12:00:00+00:00"


class Clock:  # fixed time; one scheduled send, then Ctrl+C
    def __init__(self):
        self.time, self.deadlines = NOW, []

    def now(self):
        return self.time

    def trigger_send_now(self):
        pass

    def wait_until(self, deadline):
        self.deadlines.append(deadline)
        if len(self.deadlines) > 1:
            raise KeyboardInterrupt
        self.time = deadline
        return "due"


@pytest.fixture(autouse=True)
def fakes(monkeypatch):
    clock, threads = Clock(), []
    monkeypatch.setattr(cli, "SystemClock", lambda: clock)
    monkeypatch.setattr(cli, "start_stdin_trigger", lambda *args: threads.append(args[0]))
    return clock, threads


@pytest.fixture
def listener():
    server = LocalListener()
    yield server
    server.close()


def config(tmp_path, **settings):
    path = tmp_path / "sim.toml"
    lines = (f"{k} = {v.isoformat() if isinstance(v, date) else json.dumps(v)}\n" for k, v in settings.items())
    path.write_text("".join(lines), encoding="utf-8")
    return str(path)


def received(listener):  # all bytes of the next connection, which main must have closed
    return listener.read(listener.accept(), 65536)


def check_error(code, capsys, listener, name):
    out, err = capsys.readouterr()
    assert code == 2, "exit code"
    assert out == "" and err.startswith("error: ") and err.count("\n") == 1 and name in err, err
    assert err[:-1].isprintable(), f"raw control character: {err!r}"
    assert not listener.pending(), "a connection was attempted"
    return err


@pytest.mark.parametrize("key, value", [
    ("interval_minutes", 0), ("interval_minutes", 16), ("interval_minutes", "5"), ("serial", "ABC1"),
    ("port", 0), ("sead", 1), ("format", "nope"), ("format", "two\nlines"), ("register_map", "nope.toml"),
    ("commissioning_date", date(2999, 1, 1)), ("register_map", "a\u0000b")],
    ids="abcdefghijk")  # ids keep key names out of tmp_path
def test_bad_setting(tmp_path, capsys, listener, key, value):
    code = cli.main(["--config", config(tmp_path, **{"port": listener.port, key: value}), "--once"])
    err = check_error(code, capsys, listener, key)
    if key == "register_map":
        assert err.startswith("error: register_map"), err


def test_control_characters_are_escaped(tmp_path, capsys, listener):
    path = config(tmp_path, port=listener.port, format="a\u001b[31mb\u0007\u007f\tc")
    err = check_error(cli.main(["--config", path, "--once"]), capsys, listener, "format")
    assert "a\\x1b[31mb\\x07\\x7f" in err and ("\\tc" in err or "\\x09c" in err), repr(err)


@pytest.mark.parametrize("old, new", [('"ac_power"', '"daily_energy"'), ('name = "ac_power"', 'name = "extra"')])
def test_bad_register_map_names_the_metric(tmp_path, capsys, listener, old, new):
    (tmp_path / "map.toml").write_text(MAP.replace(old, new), encoding="utf-8")
    code = cli.main(["--config", config(tmp_path, port=listener.port, register_map="map.toml")])
    check_error(code, capsys, listener, "daily_energy" if "daily" in new else "extra")


def test_missing_config_file(tmp_path, capsys, listener):
    check_error(cli.main(["--config", str(tmp_path / "absent.toml")]), capsys, listener, "absent.toml")


@pytest.mark.parametrize("offset, day, code", [
    ("+14:00", 1, 0), ("+14:00", 2, 2), ("+00:00", 1, 2)])  # NOW is already 1 July at +14:00
def test_commissioning_date_uses_local_today(tmp_path, listener, offset, day, code):
    path = config(tmp_path, port=listener.port, utc_offset=offset, commissioning_date=date(2026, 7, day))
    assert cli.main(["--config", path, "--once"]) == code
    assert listener.pending() == (code == 0)


def test_once_sends_one_configured_frame(tmp_path, capsys, listener, fakes):
    path = config(tmp_path, port=listener.port, serial="SIM-A", seed=7, utc_offset="+05:30")
    assert cli.main(["--config", path, "--once"]) == 0
    sample = generate_sample(7, 330, date(2026, 1, 1), NOW)
    register_map = load_register_map(REPO / "simulator" / "register_map.toml")
    assert received(listener) == encode_simple_v1("SIM-A", [sample], register_map)
    assert capsys.readouterr() == ("sent time=2026-06-30T17:30:00+05:30\n", "")
    assert fakes[1] == [], "stdin thread started with --once"


def test_schedule_and_stdin_thread(tmp_path, listener, fakes):
    clock, threads = fakes
    assert cli.main(["--config", config(tmp_path, port=listener.port, interval_minutes=3)]) == 0
    assert clock.deadlines[0] == NOW + 180, "interval in seconds"
    assert threads == [clock], "start_stdin_trigger(clock) once"
    assert len(Decoder().feed(received(listener))) == 2


def test_defaults_without_config(monkeypatch):
    targets = []

    class Sender:
        def __init__(self, host, port, *args):
            targets.append((host, port))

        def send(self, frame):
            pass

        def close(self):
            pass

    monkeypatch.setattr(cli, "TcpSender", Sender)
    assert cli.main(["--once"]) == 0
    assert targets == [("127.0.0.1", 19000)]


def test_once_with_nothing_listening(tmp_path, capsys):
    with socket.create_server(("127.0.0.1", 0)) as server:
        port = server.getsockname()[1]
    assert cli.main(["--config", config(tmp_path, port=port), "--once"]) == 1
    line = f"send failed target=127.0.0.1:{port} time={ISO} reason=ConnectionRefusedError\n"
    assert capsys.readouterr() == ("", line)


def test_failure_keeps_running(tmp_path, capsys):  # a 70 letter host name fails at once
    assert cli.main(["--config", config(tmp_path, host="a" * 70, port=1)]) == 0
    assert capsys.readouterr().err.count("send failed target=") == 2


def test_added_format_and_changed_decimals(tmp_path, monkeypatch, listener):
    monkeypatch.setitem(simulator.encoder.ENCODERS, "test-v2", lambda serial, samples, m: b"v2 " + serial.encode())
    assert cli.main(["--config", config(tmp_path, port=listener.port, format="test-v2"), "--once"]) == 0
    assert received(listener) == b"v2 SIM0000001"
    path = config(tmp_path, port=listener.port, register_map="map.toml")
    for decimals in (2, 1):
        (tmp_path / "map.toml").write_text(MAP.replace("decimals = 0", f"decimals = {decimals}"), encoding="utf-8")
        assert cli.main(["--config", path, "--once"]) == 0
        metric = Decoder().feed(received(listener))[0]["samples"][0]["metrics"]["ac_power"]
        assert metric["decimals"] == decimals


@pytest.mark.parametrize("settings, code", [({"format": "\u00e9\u26a0"}, 2), ({"host": "\u00e9" * 70}, 1)])
def test_messages_are_ascii_on_a_legacy_console(tmp_path, settings, code):
    result = subprocess.run(
        [sys.executable, "-m", "simulator", "--config", config(tmp_path, **settings), "--once"],
        cwd=REPO, env={**os.environ, "PYTHONIOENCODING": "cp1252"}, capture_output=True, timeout=20)
    assert result.returncode == code, result.stderr
    assert result.stderr.isascii() and result.stderr.count(b"\n") == 1, result.stderr


def test_example_file_equals_defaults():
    path = REPO / "simulator" / "simulator.example.toml"
    keys = {"host", "port", "interval_minutes", "serial", "seed", "utc_offset", "commissioning_date", "format"}
    assert keys <= set(tomllib.loads(path.read_text(encoding="utf-8"))), "list every default"
    example, default = load_config(path), load_config(None)
    assert example.register_map_path.resolve() == default.register_map_path.resolve()
    assert {**vars(example), "register_map_path": 0} == {**vars(default), "register_map_path": 0}
