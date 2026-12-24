"""F-002 step 7: schedule loop (design.md section 7; AC-2.1 to 2.3, 5.1, 5.2, 7.1 to 7.3)."""

from __future__ import annotations

import pytest
from sim_helpers import FakeClock, RecordingSender

from simulator.runner import run

START = 1000  # not a multiple of the interval


def frame(timestamp):
    return b"frame %d" % timestamp


def go(clock, sender, once=False):
    reports = []
    code = run(clock, frame, sender, 300, lambda t, reason: reports.append((t - START, reason)), once=once)
    assert sender.closed, "sender.close() was not called"
    return code, reports


def sent(sender):
    return [int(f.split()[1]) - START for f in sender.frames]


@pytest.mark.parametrize("send_now, expected", [
    ((), [0, 300, 600]),
    ((120,), [0, 120, 300, 600]),  # AC-2.2, 2.3: the schedule does not move
    ((120, 120), [0, 120, 120, 300, 600]),
    ((300,), [0, 300, 300, 600]),  # same second as a deadline: scheduled, then extra
    ((599, 601), [0, 300, 599, 600, 601]),
])
def test_schedule_and_send_now(send_now, expected):
    sender = RecordingSender()
    clock = FakeClock(START, [START + t for t in send_now], START + 14 * 60)
    code, reports = go(clock, sender)
    assert code == 0
    assert sent(sender) == expected
    assert reports == [(t, None) for t in expected]


def test_end_before_first_interval():
    sender = RecordingSender()
    go(FakeClock(START, end=START + 299), sender)
    assert sent(sender) == [0]


class SleepyClock(FakeClock):
    """The computer sleeps through the first wait and wakes 1000 s after the start."""

    def wait_until(self, deadline):
        result = super().wait_until(deadline)
        if self.waits == 1:
            self.time = START + 1000
        return result


def test_sleep_sends_only_latest_and_keeps_phase():
    sender = RecordingSender()
    go(SleepyClock(START, end=START + 1300), sender)
    assert sent(sender) == [0, 900, 1200]


@pytest.mark.parametrize("failing", [0, 1, 2])
def test_failed_send_is_reported_and_not_resent(failing):
    sender = RecordingSender({failing: "ConnectionRefusedError"})
    code, reports = go(FakeClock(START, end=START + 900), sender)
    assert code == 0
    assert sent(sender) == [0, 300, 600]
    assert reports == [(t, "ConnectionRefusedError" if i == failing else None) for i, t in enumerate([0, 300, 600])]


def test_failed_send_now_keeps_the_schedule():
    sender = RecordingSender({1: "TimeoutError"})
    _, reports = go(FakeClock(START, [START + 120], START + 600), sender)
    assert sent(sender) == [0, 120, 300]
    assert reports == [(0, None), (120, "TimeoutError"), (300, None)]


@pytest.mark.parametrize("errors, expected_code, reason", [
    ({}, 0, None),
    ({0: "ConnectionRefusedError"}, 1, "ConnectionRefusedError"),
])
def test_once(errors, expected_code, reason):
    sender = RecordingSender(errors)
    clock = FakeClock(START, [START], START + 900)
    code, reports = go(clock, sender, once=True)
    assert code == expected_code
    assert reports == [(0, reason)]
    assert sent(sender) == [0]
    assert clock.waits == 0, "once must not wait"


@pytest.mark.parametrize("attempt, once", [(0, False), (1, False), (0, True)])
def test_interrupt_during_send_returns_0_and_closes(attempt, once):
    sender = RecordingSender({attempt: KeyboardInterrupt()})
    code, _ = go(FakeClock(START, end=START + 900), sender, once=once)
    assert code == 0
    assert len(sender.frames) == attempt + 1


def test_other_errors_are_not_caught_but_sender_is_closed():
    sender = RecordingSender({0: RuntimeError("bug")})
    with pytest.raises(RuntimeError):
        run(FakeClock(START, end=START + 900), frame, sender, 300, lambda t, reason: None)
    assert sender.closed, "sender.close() was not called"
