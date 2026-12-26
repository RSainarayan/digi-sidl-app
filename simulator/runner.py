from __future__ import annotations
from typing import Callable

from simulator.sender import SendError


def run(clock, make_frame: Callable[[int], bytes], sender, interval_s: int,
        report: Callable[[int, str | None], None], once: bool = False) -> int:
    try:
        start = clock.now()
        ok = _try_send(start, make_frame, sender, report)
        if once:
            return 0 if ok else 1
        deadline = start + interval_s
        while True:
            event = clock.wait_until(deadline)
            if event == "send_now":
                ts = clock.now()
                _try_send(ts, make_frame, sender, report)
            else:  # "due"
                k = (clock.now() - start) // interval_s
                ts = start + k * interval_s
                deadline = start + (k + 1) * interval_s
                _try_send(ts, make_frame, sender, report)
    except KeyboardInterrupt:
        return 0
    finally:
        sender.close()


def _try_send(timestamp: int, make_frame: Callable[[int], bytes],
              sender, report: Callable[[int, str | None], None]) -> bool:
    try:
        sender.send(make_frame(timestamp))
        report(timestamp, None)
        return True
    except SendError as exc:
        report(timestamp, str(exc))
        return False
