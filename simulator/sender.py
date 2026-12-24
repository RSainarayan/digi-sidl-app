from __future__ import annotations

import socket


class SendError(Exception): ...


class TcpSender:
    def __init__(self, host: str, port: int, timeout_s: float = 5.0) -> None:
        self.host = host
        self.port = port
        self._timeout_s = timeout_s
        self._sock: socket.socket | None = None

    def _peer_closed(self) -> bool:
        self._sock.setblocking(False)
        try:
            for _ in range(64):
                data = self._sock.recv(4096)
                if data == b"":
                    return True
            return False
        except BlockingIOError:
            return False
        except OSError:
            self.close()
            return True
        finally:
            if self._sock is not None:
                self._sock.settimeout(self._timeout_s)

    def send(self, frame: bytes) -> None:
        if self._sock is not None and self._peer_closed():
            self.close()

        try:
            if self._sock is None:
                self._sock = socket.create_connection((self.host, self.port), timeout=self._timeout_s)
            self._sock.sendall(frame)
        except (OSError, UnicodeError) as exc:
            self.close()
            raise SendError(type(exc).__name__) from exc

    def close(self) -> None:
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None