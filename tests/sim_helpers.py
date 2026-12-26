"""Test doubles for F-002 steps 6 and 7. Imports nothing from `simulator` at import time."""

from __future__ import annotations

import select
import socket
import struct
import sys

LIMIT = 100  # calls after which a double assumes the runner is looping for ever


class LocalListener:
    """TCP listener on 127.0.0.1. Every blocking call times out after 2 seconds."""

    def __init__(self, port: int = 0):
        self.server, self.connections = socket.create_server(("127.0.0.1", port)), []
        self.server.settimeout(2)
        self.port = self.server.getsockname()[1]

    def accept(self) -> socket.socket:
        self.connections.append(self.server.accept()[0])
        self.connections[-1].settimeout(2)
        return self.connections[-1]

    def pending(self) -> bool:  # is another connection waiting?
        return bool(select.select([self.server], [], [], 0.1)[0])

    def read(self, connection: socket.socket, size: int) -> bytes:  # short only at end of stream
        data = b""
        while len(data) < size and (chunk := connection.recv(size - len(data))):
            data += chunk
        return data

    def drop(self, connection: socket.socket, abort: bool = False) -> None:  # FIN, or RST
        if abort:
            fmt = "HH" if sys.platform == "win32" else "ii"
            connection.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack(fmt, 1, 0))
        connection.close()

    def close(self) -> None:
        for sock in [*self.connections, self.server]:
            sock.close()


class FakeClock:
    """Jumps to the next event. Raises KeyboardInterrupt at `end` (nothing happens at `end`).
    A send-now time equal to the deadline: "due" is returned first, and the next call returns
    "send_now" at that same second, so neither is lost."""

    def __init__(self, start: int, send_now=(), end: int = 0):
        self.time, self.send_now, self.end = start, sorted(send_now), end
        self.waits = self.calls = 0

    def now(self) -> int:
        self.calls += 1
        assert self.calls < LIMIT, "runner is looping: too many clock calls"
        return self.time

    def wait_until(self, deadline: int) -> str:
        self.now()
        self.waits += 1
        triggered = bool(self.send_now) and self.send_now[0] < deadline
        self.time = max(self.send_now[0] if triggered else deadline, self.time)
        if self.time >= self.end:
            raise KeyboardInterrupt
        if triggered:
            self.send_now.pop(0)
        return "send_now" if triggered else "due"


class RecordingSender:
    """Records every send attempt. `errors` maps attempt number (from 0) to what it raises:
    a string means SendError(string); an exception instance is raised as it is."""

    def __init__(self, errors=None):
        self.errors, self.frames, self.closed = errors or {}, [], 0

    def send(self, frame: bytes) -> None:
        self.frames.append(frame)
        assert len(self.frames) < LIMIT, "runner is looping: too many sends"
        error = self.errors.get(len(self.frames) - 1)
        if isinstance(error, str):
            from simulator.sender import SendError  # lazy: may not exist yet
            error = SendError(error)
        if error is not None:
            raise error

    def close(self) -> None:
        self.closed += 1
