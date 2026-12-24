"""F-002 step 1: simulator settings (design.md section 3; AC-1.1, 1.2, 1.3, 1.5, 1.6, 1.7)."""

from __future__ import annotations

import dataclasses
from datetime import date, datetime
from pathlib import Path

import pytest

import simulator.config
from simulator.config import Config, ConfigError, load_config, parse_config

DEFAULT_MAP = Path(simulator.config.__file__).parent / "register_map.toml"
DEFAULTS = {
    "host": "127.0.0.1",
    "port": 19000,
    "interval_minutes": 5,
    "serial": "SIM0000001",
    "seed": 1,
    "utc_offset_minutes": 0,  # TOML key is utc_offset
    "commissioning_date": date(2026, 1, 1),
    "format": "simple-v1",
    "register_map_path": DEFAULT_MAP,  # TOML key is register_map
}


def check_defaults(cfg):
    assert isinstance(cfg, Config)
    for name, want in DEFAULTS.items():
        got = getattr(cfg, name)
        assert got == want, f"default {name}: got {got!r}, want {want!r}"


def test_defaults(tmp_path):
    check_defaults(parse_config({}, tmp_path))
    check_defaults(load_config(None))


def test_config_is_frozen_and_error_is_value_error(tmp_path):
    assert issubclass(ConfigError, ValueError)
    with pytest.raises(dataclasses.FrozenInstanceError):
        parse_config({}, tmp_path).port = 1


VALID = [  # TOML key, TOML value, Config field, expected field value
    ("host", "example.test", "host", "example.test"),
    ("port", 1, "port", 1),
    ("port", 65535, "port", 65535),
    ("interval_minutes", 1, "interval_minutes", 1),
    ("interval_minutes", 15, "interval_minutes", 15),
    ("seed", 0, "seed", 0),
    ("seed", 10**12, "seed", 10**12),
    ("seed", 2**63 - 1, "seed", 2**63 - 1),
    ("serial", "SIM", "serial", "SIM"),
    ("serial", "SIM" + "a" * 29, "serial", "SIM" + "a" * 29),
    ("serial", "SIM-Ab9", "serial", "SIM-Ab9"),
    ("utc_offset", "+14:00", "utc_offset_minutes", 840),
    ("utc_offset", "-12:00", "utc_offset_minutes", -720),
    ("utc_offset", "+05:30", "utc_offset_minutes", 330),
    ("utc_offset", "-05:30", "utc_offset_minutes", -330),
    ("utc_offset", "-00:30", "utc_offset_minutes", -30),
    ("commissioning_date", date(2000, 1, 1), "commissioning_date", date(2000, 1, 1)),
    ("format", "other-v9", "format", "other-v9"),  # known names are checked in step 5, not here
]


@pytest.mark.parametrize("key, value, field, want", VALID, ids=[f"{v[0]}={v[1]}" for v in VALID])
def test_valid_value(tmp_path, key, value, field, want):
    got = getattr(parse_config({key: value}, tmp_path), field)
    assert got == want, f"{key}={value!r}: {field} is {got!r}, want {want!r}"


BAD = {  # TOML key -> values that must be rejected
    "host": ["", 127, "a\u0000b", "\u001b", "a\nb", "a\u007f", 16**6000],
    "port": [0, 65536, True, 5.0, "5", 2**63, 16**6000, -(16**6000)],
    "interval_minutes": [0, 16, True, 5.0, "5", 2**63, 16**6000],
    "seed": [-1, True, 5.0, "5", 2**63, -(2**63), 16**6000],
    "serial": ["ABC0000001", "sim0000001", "SIM_1", "SIM" + "1" * 30, "SIM1\n", "SIM\u00e9", 1],
    "utc_offset": ["05:30", "+5:30", "+05:60", "+14:01", "-12:01", "+05:30\n", 330],
    "commissioning_date": [date(1999, 12, 31), datetime(2026, 1, 1, 12, 0), "2026-01-01"],
    "format": ["", 1],
    "register_map": ["", 1, "//h/s/m.toml", "\\\\h\\s\\m.toml", "/\\h/s", "\\/h/s"],
}
BAD_CASES = [(key, value) for key, values in BAD.items() for value in values]


def short(value):  # a huge integer cannot be printed
    return f"{value.bit_length()}bit" if type(value) is int and abs(value) >= 2**63 else repr(value)


def check_rejected(tmp_path, key, value):
    try:
        cfg = parse_config({key: value}, tmp_path)
    except ConfigError as error:
        message = str(error)
        assert key in message, f"error for {key}={short(value)} must contain {key!r}: {message!r}"
        return message
    pytest.fail(f"{key}={short(value)} must raise ConfigError, but was accepted")


@pytest.mark.parametrize("key, value", BAD_CASES, ids=[f"{k}={short(v)}" for k, v in BAD_CASES])
def test_bad_value_names_the_toml_key(tmp_path, key, value):
    message = check_rejected(tmp_path, key, value)
    assert len(message) < 200, "do not echo a very long number"
    for field in ("utc_offset_minutes", "register_map_path"):
        assert field not in message, f"name the TOML key {key!r}, not the field: {message!r}"


@pytest.mark.parametrize("key", ["intervall_minutes", "utc_offset_minutes", "register_map_path"])
def test_unknown_key_is_named(tmp_path, key):
    check_rejected(tmp_path, key, 5)


def test_register_map_is_joined_to_base_dir(tmp_path):
    cfg = parse_config({"register_map": "maps/my.toml"}, tmp_path)
    assert cfg.register_map_path == tmp_path / "maps" / "my.toml"
    absolute = tmp_path / "abs.toml"
    assert parse_config({"register_map": str(absolute)}, Path("base")).register_map_path == absolute


def test_given_default_map_name_is_not_the_shipped_file(tmp_path):
    cfg = parse_config({"register_map": "register_map.toml"}, tmp_path)
    assert cfg.register_map_path == tmp_path / "register_map.toml"


def write(tmp_path, content: bytes) -> Path:
    path = tmp_path / "sim.toml"
    path.write_bytes(content)
    return path


def test_load_good_file(tmp_path):
    path = write(tmp_path, b'port = 2000\nutc_offset = "+05:30"\n'
                 b'commissioning_date = 2025-03-04\nregister_map = "my.toml"\n')
    cfg = load_config(path)
    assert (cfg.port, cfg.utc_offset_minutes) == (2000, 330)
    assert cfg.commissioning_date == date(2025, 3, 4)
    assert cfg.register_map_path == tmp_path / "my.toml"  # the config file's folder
    assert cfg.interval_minutes == 5


def test_load_empty_file_gives_defaults(tmp_path):
    check_defaults(load_config(write(tmp_path, b"")))


@pytest.mark.parametrize("content", [None, b"port = \n", b'host = "\xff"\n',
                                     b"seed = " + b"1" * 5000 + b"\n", b"seed = " + b"[" * 20000],
                         ids=["missing-file", "broken-toml", "not-utf8", "huge-number", "deep-nesting"])
def test_load_unreadable_file(tmp_path, content):
    path = tmp_path / "absent.toml" if content is None else write(tmp_path, content)
    with pytest.raises(ConfigError):
        load_config(path)
