from __future__ import annotations

import json

from simulator.config import ConfigError
from simulator.model import Sample, local_iso
from simulator.register_map import METRIC_UNITS, MetricEntry


def encode_simple_v1(serial: str, samples: list[Sample], register_map: dict[str, MetricEntry]) -> bytes:
    """Encode samples to simple-v1 frame format."""
    obj = {
        "format": "simple-v1",
        "logger_id": serial,
        "samples": []
    }

    for sample in samples:
        metrics = {}
        for name in METRIC_UNITS:
            entry = register_map[name]
            raw_val = sample.values[name] // 10 ** (3 - entry.decimals)
            metrics[name] = {
                "raw": raw_val,
                "decimals": entry.decimals,
                "unit": entry.unit
            }

        obj["samples"].append({
            "timestamp": local_iso(sample.timestamp, sample.utc_offset_minutes),
            "quality": sample.quality,
            "metrics": metrics
        })

    return json.dumps(obj, separators=(",", ":"), ensure_ascii=True).encode("ascii") + b"\n"


ENCODERS = {"simple-v1": encode_simple_v1}


def get_encoder(name: str):
    """Get an encoder by name; raises ConfigError for unknown names."""
    if name not in ENCODERS:
        raise ConfigError(f"Unknown format: {name}")
    return ENCODERS[name]
