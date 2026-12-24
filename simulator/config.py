from __future__ import annotations

import dataclasses
import re
from datetime import date
from pathlib import Path

import tomllib


class ConfigError(ValueError):
    """Configuration parsing error."""


@dataclasses.dataclass(frozen=True)
class Config:
    host: str
    port: int
    interval_minutes: int
    serial: str
    seed: int
    utc_offset_minutes: int
    commissioning_date: date
    format: str
    register_map_path: Path


def _is_integer(value):
    return type(value) is int


def _parse_utc_offset(offset: str) -> int:
    """Convert ±HH:MM offset to minutes."""
    if not re.fullmatch(r"[+-][0-9]{2}:[0-9]{2}", offset):
        raise ConfigError(f"Invalid utc_offset value: {offset!r}")

    sign = 1 if offset[0] != "-" else -1
    hours, minutes = int(offset[1:3]), int(offset[4:6])

    # Valid minute range is 0-59
    if minutes > 59:
        raise ConfigError(f"Invalid utc_offset value: {offset!r}")

    total_minutes = sign * (hours * 60 + minutes)

    # Valid range: -12:00 to +14:00
    if total_minutes < -720 or total_minutes > 840:
        raise ConfigError(f"Invalid utc_offset value: {offset!r}")

    return total_minutes


def _validate_serial(serial: str) -> str:
    """Validate serial number."""
    if type(serial) is not str:
        raise ConfigError(f"Invalid serial value: {serial!r}")

    pattern = r"^SIM[a-zA-Z0-9-]{0,29}$"
    if not re.fullmatch(pattern, serial):
        raise ConfigError(f"Invalid serial value: {serial!r}")
    return serial


def _validate_commissioning_date(value) -> date:
    """Validate commissioning date."""
    if type(value) is not date:
        raise ConfigError(f"Invalid commissioning_date value: {value!r}")
    if value < date(2000, 1, 1):
        raise ConfigError(f"Invalid commissioning_date value: {value!r}")
    return value


def parse_config(data: dict, base_dir: Path) -> Config:
    """Parse configuration from a dict, with default values."""
    # TOML keys to field name mappings
    KEY_TO_FIELD = {
        "host": "host",
        "port": "port",
        "interval_minutes": "interval_minutes",
        "serial": "serial",
        "seed": "seed",
        "utc_offset": "utc_offset_minutes",
        "commissioning_date": "commissioning_date",
        "format": "format",
        "register_map": "register_map_path",
    }

    # Defaults keyed by TOML name (not field name)
    defaults = {
        "host": "127.0.0.1",
        "port": 19000,
        "interval_minutes": 5,
        "serial": "SIM0000001",
        "seed": 1,
        "utc_offset": "+00:00",
        "commissioning_date": date(2026, 1, 1),
        "format": "simple-v1",
        "register_map": "register_map.toml",
    }

    # Reject unknown keys first (using TOML names)
    known_keys = set(KEY_TO_FIELD.keys())
    if not set(data.keys()).issubset(known_keys):
        unknown = set(data.keys()) - known_keys
        for key in sorted(unknown):
            raise ConfigError(f"Unknown config key: {key!r}")

    # Reject huge integers first: Python refuses to print very long ones, even in an error message
    for key, value in data.items():
        if _is_integer(value) and abs(value) >= 2**63:
            raise ConfigError(f"Invalid {key} value: number too large")

    # Build merged dict with field names, starting from defaults converted to field names
    field_defaults = {KEY_TO_FIELD[k]: v for k, v in defaults.items()}
    merged = dict(field_defaults)

    # Merge data over defaults (renaming keys to field names first)
    for key, value in data.items():
        field_name = KEY_TO_FIELD[key]
        merged[field_name] = value

    # Validate host is non-empty string
    if not isinstance(merged["host"], str):
        raise ConfigError(f"Invalid host value: {merged['host']!r}")
    if merged["host"].strip() == "":
        raise ConfigError(f"Invalid host value: {merged['host']!r}")

    if any(ord(c) < 32 or ord(c) == 127 for c in merged["host"]):
        raise ConfigError(f"Invalid host value: {merged['host']!r}")

    # Validate port
    if not isinstance(merged["port"], int) or isinstance(merged["port"], bool):
        raise ConfigError(f"Invalid port value: {merged['port']!r}")
    if merged["port"] < 1 or merged["port"] > 65535:
        raise ConfigError(f"Invalid port value: {merged['port']!r}")

    # Validate interval_minutes
    if not isinstance(merged["interval_minutes"], int) or isinstance(merged["interval_minutes"], bool):
        raise ConfigError(f"Invalid interval_minutes value: {merged['interval_minutes']!r}")
    if merged["interval_minutes"] < 1 or merged["interval_minutes"] > 15:
        raise ConfigError(f"Invalid interval_minutes value: {merged['interval_minutes']!r}")

    # Validate seed
    if not isinstance(merged["seed"], int) or isinstance(merged["seed"], bool):
        raise ConfigError(f"Invalid seed value: {merged['seed']!r}")
    if merged["seed"] < 0:
        raise ConfigError(f"Invalid seed value: {merged['seed']!r}")

    # Validate serial
    merged["serial"] = _validate_serial(merged["serial"])

    # Validate utc_offset_minutes (was utc_offset in TOML) - must be string and valid format
    if not isinstance(merged["utc_offset_minutes"], str):
        raise ConfigError(f"Invalid utc_offset value: {merged['utc_offset_minutes']!r}")

    try:
        merged["utc_offset_minutes"] = _parse_utc_offset(merged["utc_offset_minutes"])
    except ConfigError:
        raise

    # Validate commissioning_date
    try:
        merged["commissioning_date"] = _validate_commissioning_date(merged["commissioning_date"])
    except ConfigError:
        raise

    # format is only checked for non-empty string here (known names in later step)
    if not isinstance(merged["format"], str) or merged["format"].strip() == "":
        raise ConfigError(f"Invalid format value: {merged['format']!r}")

    # register_map_path defaults to relative file next to config.py
    default_register_map = Path(__file__).parent / "register_map.toml"
    if not isinstance(merged["register_map_path"], str):
        raise ConfigError(f"Invalid register_map value: {merged['register_map_path']!r}")
    if merged["register_map_path"] == "":
        raise ConfigError(f"Invalid register_map value: {merged['register_map_path']!r}")

    # On Windows, opening a network path can send the user's login to that server
    if len(merged["register_map_path"]) > 1 and all(c in "/\\" for c in merged["register_map_path"][:2]):
        raise ConfigError(f"Invalid register_map value: network paths are not allowed: {merged['register_map_path']!r}")

    # Decide by whether user gave the key, not by its text
    if "register_map" in data:
        merged["register_map_path"] = base_dir / merged["register_map_path"]
    else:
        merged["register_map_path"] = default_register_map

    return Config(**merged)


def load_config(path: Path | None) -> Config:
    """Load configuration from a TOML file or use defaults."""
    path = Path(path) if path else None
    if path is None:
        return parse_config({}, Path())

    try:
        with path.open("rb") as f:
            data = tomllib.load(f)
    except OSError as e:
        raise ConfigError(f"Config file cannot be read: {path}") from e
    except (ValueError, RecursionError) as e:
        raise ConfigError(f"Config file is not valid TOML: {path}") from e

    return parse_config(data, path.parent)
