"""F-002 step 2: register map (design.md section 4; AC-4.5, 4.6)."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest

import simulator.register_map
from simulator.config import ConfigError
from simulator.register_map import METRIC_UNITS, MetricEntry, load_register_map

SHIPPED = Path(simulator.register_map.__file__).with_name("register_map.toml")
TABLE = [  # name, unit, shipped decimals; register is PLACEHOLDER-01 to -08 in this order
    ("ac_power", "W", 0), ("daily_energy", "kWh", 3), ("total_energy", "kWh", 3), ("pv_voltage", "V", 1),
    ("pv_current", "A", 2), ("grid_voltage", "V", 1), ("grid_frequency", "Hz", 2), ("temperature", "degC", 1),
]
NAMES = [row[0] for row in TABLE]
STATUS = "\u26a0 needs verification"


def entry(name, unit, decimals="1", register='"R"', status='"s"'):
    """One [[metric]] block; decimals, register and status are raw TOML text, None leaves the key out."""
    fields = {"name": f'"{name}"', "unit": f'"{unit}"', "decimals": decimals,
              "register": register, "status": status}
    return "[[metric]]\n" + "".join(f"{k} = {v}\n" for k, v in fields.items() if v is not None)


def good(skip=None, **changed):
    """A valid map without metric `skip`; `changed` applies to pv_current only."""
    return "".join(entry(n, u, **(changed if n == "pv_current" else {})) for n, u, _ in TABLE if n != skip)


def load(tmp_path_factory, content: str | bytes):
    path = tmp_path_factory.mktemp("m") / "map.toml"  # no metric name in the path
    path.write_bytes(content.encode("utf-8") if isinstance(content, str) else content)
    return load_register_map(path)


def test_metric_units_are_in_table_order():
    assert list(METRIC_UNITS.items()) == [(n, u) for n, u, _ in TABLE]


def test_shipped_file():
    loaded = load_register_map(SHIPPED)
    assert list(loaded) == NAMES
    for number, (name, unit, decimals) in enumerate(TABLE, 1):
        assert loaded[name] == MetricEntry(name, unit, decimals, f"PLACEHOLDER-{number:02d}", STATUS)
    with pytest.raises(dataclasses.FrozenInstanceError):
        loaded["ac_power"].decimals = 2

def test_file_order_does_not_matter(tmp_path_factory):
    text = "".join(entry(n, u) for n, u, _ in reversed(TABLE))
    assert list(load(tmp_path_factory, text)) == NAMES


@pytest.mark.parametrize("decimals", [0, 3])
def test_changed_entry_is_used(tmp_path_factory, decimals):
    loaded = load(tmp_path_factory, good(decimals=str(decimals), register='"X-9"', status='"checked"'))
    assert loaded["pv_current"] == MetricEntry("pv_current", "A", decimals, "X-9", "checked")


BAD_FIELD = {
    "decimals=-1": {"decimals": "-1"}, "decimals=4": {"decimals": "4"}, "decimals=1.0": {"decimals": "1.0"},
    "decimals=true": {"decimals": "true"}, "decimals=text": {"decimals": '"1"'},
    "no-decimals": {"decimals": None}, "empty-register": {"register": '""'}, "no-register": {"register": None},
    "number-register": {"register": "5"}, "empty-status": {"status": '""'}, "no-status": {"status": None},
}


@pytest.mark.parametrize("changed", BAD_FIELD.values(), ids=BAD_FIELD.keys())
def test_bad_field_names_the_metric(tmp_path_factory, changed):
    with pytest.raises(ConfigError, match="pv_current"):
        load(tmp_path_factory, good(**changed))


BAD_METRIC = {  # id -> (file text, metric the error must name)
    "wrong-unit": (good(skip="pv_current") + entry("pv_current", "mA"), "pv_current"),
    "unknown": (good() + entry("wind_speed", "W"), "wind_speed"),
    "missing-first": (good(skip="ac_power"), "ac_power"),
    "missing-last": (good(skip="temperature"), "temperature"),
    "duplicate": (good() + entry("grid_voltage", "V"), "grid_voltage"),
    "huge-unit": (good(skip="pv_current") + entry("pv_current", "A").replace('"A"', "0x" + "f" * 6000),
                  "pv_current"),
}


@pytest.mark.parametrize("text, name", BAD_METRIC.values(), ids=BAD_METRIC.keys())
def test_bad_metric_is_named(tmp_path_factory, text, name):
    with pytest.raises(ConfigError, match=name):
        load(tmp_path_factory, text)


UNREADABLE = {
    "empty": "", "no-metric-list": 'title = "x"\n', "not-a-list": "metric = 5\n",
    "single-table": '[metric]\nname = "ac_power"\n', "list-of-numbers": "metric = [1]\n",
    "no-name": good() + '[[metric]]\nunit = "W"\n', "broken-toml": "[[metric]\n", "not-utf8": b'x = "\xff"\n',
    "huge-number": "x = " + "1" * 5000 + "\n", "deep-nesting": "x = " + "[" * 20000,
}


@pytest.mark.parametrize("content", UNREADABLE.values(), ids=UNREADABLE.keys())
def test_bad_file(tmp_path_factory, content):
    with pytest.raises(ConfigError):
        load(tmp_path_factory, content)


@pytest.mark.parametrize("name", ["absent.toml", "a\x00b"], ids=["absent", "null-char"])
def test_missing_file(tmp_path, name):
    with pytest.raises(ConfigError):
        load_register_map(tmp_path / name)
