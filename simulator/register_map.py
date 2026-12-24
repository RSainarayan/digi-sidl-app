from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import tomllib

from simulator.config import ConfigError

METRIC_UNITS: dict[str, str] = {
    "ac_power": "W",
    "daily_energy": "kWh",
    "total_energy": "kWh",
    "pv_voltage": "V",
    "pv_current": "A",
    "grid_voltage": "V",
    "grid_frequency": "Hz",
    "temperature": "degC",
}

STATUS: str = "\u26a0 needs verification"


@dataclass(frozen=True)
class MetricEntry:
    name: str
    unit: str
    decimals: int
    register: str
    status: str


def load_register_map(path: Path) -> dict[str, MetricEntry]:
    try:
        with path.open("rb") as f:
            data = tomllib.load(f)
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as e:
        raise ConfigError(f"Cannot read {path}: {e}") from e

    metrics = data.get("metric")
    if not isinstance(metrics, list):
        raise ConfigError("'metric' must be a list")

    seen_names: set[str] = set()
    loaded: dict[str, MetricEntry] = {}

    for item in metrics:
        if not isinstance(item, dict):
            raise ConfigError("Each metric must be a table with a 'name' field")

        name = item.get("name")
        if name is None or not isinstance(name, str):
            raise ConfigError("Metric must have a 'name' that is a string")

        if name not in METRIC_UNITS:
            raise ConfigError(f"Unknown metric name: {name}")

        if name in seen_names:
            raise ConfigError(f"Duplicate metric name: {name}")
        seen_names.add(name)

        unit = item.get("unit")
        if unit != METRIC_UNITS[name]:
            raise ConfigError(f"Wrong unit for {name}: expected {METRIC_UNITS[name]}, got {unit}")

        decimals_raw = item.get("decimals")
        if not isinstance(decimals_raw, int) or type(decimals_raw) is not int or not (0 <= decimals_raw <= 3):
            raise ConfigError(f"Invalid decimals for {name}: expected int 0-3")
        decimals = decimals_raw

        register = item.get("register")
        if not isinstance(register, str) or register == "":
            raise ConfigError(f"Register for {name} must be a non-empty string")

        status = item.get("status")
        if not isinstance(status, str) or status == "":
            raise ConfigError(f"Status for {name} must be a non-empty string")

        loaded[name] = MetricEntry(name, unit, decimals, register, status)

    missing = seen_names.symmetric_difference(set(METRIC_UNITS.keys()))
    if missing:
        for name in missing:
            raise ConfigError(f"Missing metric: {name}")

    key_order = list(METRIC_UNITS.keys())
    return dict(sorted(loaded.items(), key=lambda x: key_order.index(x[0])))

