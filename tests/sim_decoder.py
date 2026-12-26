"""Test decoder for frame format simple-v1, written only from design.md section 6.

It must not import anything from the simulator package.
"""

from __future__ import annotations

import json

MAX_FRAME = 4096  # bytes, including the ending 0x0A


class Decoder:
    """Collect bytes of one connection and return the complete frames."""

    def __init__(self) -> None:
        self.buffer = b""

    def feed(self, data: bytes) -> list[dict]:
        *lines, self.buffer = (self.buffer + data).split(b"\n")
        frames = []
        for line in lines:
            assert len(line) < MAX_FRAME, f"frame too long: {len(line) + 1} bytes"
            assert b"\r" not in line, "0x0D inside a frame"
            frames.append(json.loads(line.decode("ascii")))
        return frames
