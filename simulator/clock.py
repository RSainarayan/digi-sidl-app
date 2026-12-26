from __future__ import annotations
import queue
import threading
import time


class SystemClock:
    def __init__(self) -> None:
        self._triggers = queue.Queue()

    def now(self) -> int:
        return int(time.time())

    def trigger_send_now(self) -> None:
        self._triggers.put(None)

    def wait_until(self, deadline: int) -> str:
        while True:
            remaining = deadline - time.time()
            if remaining <= 0:
                return "due"
            try:
                # Short waits: on Windows a long queue wait does not react to Ctrl+C.
                self._triggers.get(timeout=min(remaining, 0.5))
                return "send_now"
            except queue.Empty:
                continue


def start_stdin_trigger(clock: SystemClock, stream=None) -> threading.Thread:
    """Start a thread that reads stdin and triggers send_now per line."""
    # Do not use sys.stdin: a blocked buffered read can crash Python at exit.

    def _stdin_loop():
        try:
            s = stream if stream is not None else open(0, "rb", buffering=0, closefd=False)
            for line in s:  # iterating over file-like object yields lines
                clock.trigger_send_now()
        except (OSError, ValueError):
            pass

    thread = threading.Thread(target=_stdin_loop, daemon=True)
    thread.start()
    return thread