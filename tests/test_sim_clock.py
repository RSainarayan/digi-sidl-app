"""F-002 step 8: real clock and the "send now" trigger (ADR-003; AC-2.2)."""

from __future__ import annotations

import io
import queue
import threading
import time

import pytest

from simulator.clock import SystemClock, start_stdin_trigger


def wait(clock, seconds):
    """clock.wait_until(now + seconds), failing instead of hanging."""
    result = []
    deadline = clock.now() + seconds
    thread = threading.Thread(target=lambda: result.append(clock.wait_until(deadline)), daemon=True)
    thread.start()
    thread.join(2.5)
    assert result, "wait_until did not return"
    return result[0]


def test_now_is_whole_seconds():
    before = int(time.time())
    now = SystemClock().now()
    assert type(now) is int and before <= now <= int(time.time())


def test_past_deadline_is_due_at_once():
    clock = SystemClock()
    began = time.monotonic()
    assert wait(clock, -10) == "due"
    assert wait(clock, 0) == "due"
    assert time.monotonic() - began < 0.3


def test_waits_for_the_deadline():
    clock = SystemClock()
    deadline = clock.now() + 1
    assert clock.wait_until(deadline) == "due"
    assert time.time() >= deadline, "returned early"


def test_triggers_before_a_wait_are_not_merged():
    clock = SystemClock()
    clock.trigger_send_now()
    clock.trigger_send_now()
    assert wait(clock, -10) == "due"  # a passed deadline does not consume a trigger
    assert wait(clock, 2) == "send_now"
    assert wait(clock, 2) == "send_now"
    assert wait(clock, 1) == "due"


def test_trigger_during_a_wait_taken_in_short_steps(monkeypatch):
    timeouts, get = [], queue.Queue.get

    def record(self, block=True, timeout=None):
        timeouts.append(timeout)
        return get(self, block, timeout)

    monkeypatch.setattr(queue.Queue, "get", record)
    clock = SystemClock()
    timer = threading.Timer(0.1, clock.trigger_send_now)
    timer.start()
    began = time.monotonic()
    assert wait(clock, 3) == "send_now"
    assert time.monotonic() - began < 1
    assert timeouts and all(t is not None and t <= 0.5 for t in timeouts), "queue wait must be 0.5 s or less"
    timer.join(1)


@pytest.mark.parametrize("data", [b"\n\n", b"send\r\nnow\n"])
def test_stdin_one_trigger_per_line(data):
    clock = SystemClock()
    thread = start_stdin_trigger(clock, io.BytesIO(data))
    assert thread.daemon
    thread.join(2)
    assert not thread.is_alive(), "thread must end at end of input"
    assert wait(clock, 2) == "send_now"
    assert wait(clock, 2) == "send_now"
    assert wait(clock, 1) == "due", "one trigger per line"


@pytest.mark.parametrize("error", [OSError, ValueError])
def test_stdin_errors_end_the_thread_quietly(monkeypatch, error):
    class Broken(io.RawIOBase):
        def readable(self):
            return True

        def readinto(self, buffer):
            raise error("broken")

    crashes = []
    monkeypatch.setattr(threading, "excepthook", crashes.append)
    thread = start_stdin_trigger(SystemClock(), Broken())
    thread.join(2)
    assert thread.daemon and not thread.is_alive()
    assert not crashes, "the error escaped the thread"
