from __future__ import annotations

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

from simulator.clock import SystemClock, start_stdin_trigger
from simulator.config import ConfigError, load_config
from simulator.encoder import get_encoder
from simulator.model import generate_sample, local_iso
from simulator.register_map import load_register_map
from simulator.runner import run
from simulator.sender import TcpSender


def _ascii(text: str) -> str:
    text = text.encode("ascii", "backslashreplace").decode("ascii")
    return "".join(c if c.isprintable() else repr(c)[1:-1] for c in text)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="simulator", description="Simulate inverter data transmission")
    parser.add_argument("--config", metavar="PATH", help="Configuration file path")
    parser.add_argument("--once", action="store_true", help="Run once and exit")
    args = parser.parse_args(argv)

    clock = SystemClock()

    try:
        config = load_config(Path(args.config) if args.config else None)
        encode = get_encoder(config.format)
        try:
            register_map = load_register_map(config.register_map_path)
        except ConfigError as exc:
            raise ConfigError(f"register_map: {exc}") from exc

        today = date(1970, 1, 1) + timedelta(days=(clock.now() + config.utc_offset_minutes * 60) // 86400)
        if config.commissioning_date > today:
            raise ConfigError("commissioning_date is after today's local date")
    except ConfigError as exc:
        print(_ascii(f"error: {exc}"), file=sys.stderr, flush=True)
        return 2

    def make_frame(timestamp) -> bytes:
        sample = generate_sample(config.seed, config.utc_offset_minutes, config.commissioning_date, timestamp)
        return encode(config.serial, [sample], register_map)

    def report(timestamp, reason):
        when = local_iso(timestamp, config.utc_offset_minutes)
        if reason is None:
            print(f"sent time={when}", flush=True)
        else:
            print(_ascii(f"send failed target={config.host}:{config.port} time={when} reason={reason}"), file=sys.stderr, flush=True)

    if not args.once:
        start_stdin_trigger(clock)

    return run(clock, make_frame, TcpSender(config.host, config.port), config.interval_minutes * 60, report, once=args.once)