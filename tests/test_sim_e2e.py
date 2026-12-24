"""Step 10: `python -m simulator` as a real process (AC-2.2, 3.1, 7.3)."""

from __future__ import annotations

import contextlib
import hashlib
import os
import signal
import subprocess
import sys
import threading
from datetime import datetime
from pathlib import Path

import pytest

from sim_decoder import Decoder
from sim_helpers import LocalListener
from test_sim_golden import GOLDEN

REPO = Path(__file__).resolve().parents[1]


@contextlib.contextmanager
def process(*args):  # killed after 20 seconds, and always on leaving
    env = {k: v for k, v in os.environ.items() if k != "PYTHONUNBUFFERED"}  # so a missing flush shows
    proc = subprocess.Popen([sys.executable, *args], cwd=REPO, env=env, stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    watchdog = threading.Timer(20, proc.kill)
    watchdog.start()
    try:
        yield proc
    finally:
        watchdog.cancel()
        proc.kill()
        proc.communicate()


@pytest.fixture
def listener():
    server = LocalListener()
    server.server.settimeout(5)
    yield server
    server.close()


def read_frame(connection, decoder):
    while not (frames := decoder.feed(data := connection.recv(4096))):
        assert data, "connection closed before a full frame"
    assert len(frames) == 1, "more than one frame"
    return frames[0]


def when(frame):
    return datetime.fromisoformat(frame["samples"][0]["timestamp"]).timestamp()


def started(tmp_path, listener):
    path = tmp_path / "sim.toml"
    path.write_text(f"port = {listener.port}\n", encoding="utf-8")
    return process("-m", "simulator", "--config", str(path))


def test_enter_sends_a_second_frame(tmp_path, listener):
    with started(tmp_path, listener) as proc:
        connection, decoder = listener.accept(), Decoder()
        first = read_frame(connection, decoder)
        assert proc.stdout.readline().startswith(b"sent time="), "no flushed success line"
        proc.stdin.write(b"\n")
        proc.stdin.flush()
        second = read_frame(connection, decoder)
        assert proc.stdout.readline().startswith(b"sent time="), "no second success line"
        assert 0 <= when(second) - when(first) < 10, "send now must use the current time"


@pytest.mark.skipif(sys.platform == "win32", reason="SIGINT cannot be sent to a child on Windows; check by hand")
def test_ctrl_c_exits_cleanly_with_stdin_open(tmp_path, listener):
    with started(tmp_path, listener) as proc:
        connection = listener.accept()
        read_frame(connection, Decoder())
        proc.stdout.readline()
        proc.send_signal(signal.SIGINT)
        assert proc.wait(timeout=5) == 0, "exit code"
        assert proc.stderr.read() == b"", "stderr must be empty"
        assert connection.recv(1) == b"", "connection not closed"


# runs cli.main with the clock fixed, so two separate processes encode the same timestamp
FIXED = """import sys, simulator.cli as cli
class Fixed(cli.SystemClock):
    def now(self): return int(sys.argv[2])
cli.SystemClock = Fixed
sys.exit(cli.main(["--config", sys.argv[1], "--once"]))"""


def test_two_processes_send_identical_bytes(tmp_path, listener):
    path = tmp_path / "sim.toml"
    path.write_text(f"port = {listener.port}\n", encoding="utf-8")
    timestamp, _, digest = GOLDEN[-1]
    frames = []
    for _ in range(2):
        with process("-c", FIXED, str(path), str(timestamp)) as proc:
            connection = listener.accept()
            frames.append(listener.read(connection, 8192))  # until the process closes
            assert proc.wait(timeout=5) == 0, "exit code"
    assert frames[0] == frames[1], "runs differ"
    assert hashlib.sha256(frames[0]).hexdigest() == digest, "differs from the stored frame"
