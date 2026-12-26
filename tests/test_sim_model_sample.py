"""F-002 step 4: full sample (design.md section 5; AC-3.2 to 3.11)."""

from __future__ import annotations

import dataclasses
from datetime import date

import pytest

from simulator.model import Sample, generate_sample, local_iso

FIRST = date(2026, 1, 1)
T0 = 20454 * 86400  # 2026-01-01T00:00:00Z
NAMES = "ac_power daily_energy total_energy pv_voltage pv_current grid_voltage grid_frequency temperature".split()
EXACT = {  # id -> (seed, offset minutes, timestamp, values in thousandths, in NAMES order)
    "first-day-noon": (1, 0, T0 + 43200, [4304000, 17216, 17216, 366800, 12100, 229400, 50020, 41900]),
    "day3-0700+0530": (1, 330, T0 + 178200, [1131000, 582, 68630, 373300, 3130, 234800, 49950, 25600]),
    "day2-night": (2, 0, T0 + 169200, [0, 35696, 69024, 0, 0, 232000, 49950, 20100]),
}


@pytest.mark.parametrize("seed, offset, timestamp, numbers", EXACT.values(), ids=EXACT.keys())
def test_exact_values(seed, offset, timestamp, numbers):
    sample = generate_sample(seed, offset, FIRST, timestamp)
    assert sample.values == dict(zip(NAMES, numbers))
    assert all(type(v) is int for v in sample.values.values()), "integers only"
    assert (sample.timestamp, sample.utc_offset_minutes, sample.quality) == (timestamp, offset, "good")
    with pytest.raises(dataclasses.FrozenInstanceError):
        sample.quality = Sample(0, 0, {}).quality  # frozen; quality has a default


LIMITS = [(0, 5000000), None, None, (0, 600000), (0, 20000), (207000, 253000), (49500, 50500), (-10000, 85000)]


def broken_rule(v, s, previous):
    """Return the first broken rule as text, or None. s = seconds after local midnight."""
    for name, limit in zip(NAMES, LIMITS):
        if limit and not limit[0] <= v[name] <= limit[1]:
            return f"{name}={v[name]} outside {limit}"
    power, daily, total = v["ac_power"], v["daily_energy"], v["total_energy"]
    if not 21600 <= s < 64800 and (power or v["pv_current"]):
        return f"night: ac_power={power} pv_current={v['pv_current']}"
    if power * 1000 > v["pv_voltage"] * v["pv_current"]:
        return f"ac_power={power} above pv_voltage x pv_current"
    if s < 60 and daily != 0:
        return f"daily_energy={daily} at the start of a day"
    if previous:
        step = total - previous["total_energy"]
        if step < 0:
            return f"total_energy fell by {-step}"
        day_step = daily - previous["daily_energy"]
        if s >= 60 and not (0 <= day_step == step <= 5000 * 60 // 3600 + 1):
            return f"one minute: daily_energy +{day_step}, total_energy +{step}"


@pytest.mark.parametrize("offset", [0, 330], ids=["utc", "+05:30"])
@pytest.mark.parametrize("seed", [0, 1, 2, 12345])
def test_every_minute_for_three_days(seed, offset):
    previous = None
    for minute in range(3 * 1440):
        timestamp = T0 - offset * 60 + minute * 60  # starts at local midnight
        values = generate_sample(seed, offset, FIRST, timestamp).values
        problem = broken_rule(values, minute * 60 % 86400, previous)
        if problem:
            pytest.fail(f"{local_iso(timestamp, offset)} {problem}")
        previous = values


@pytest.mark.parametrize("seed", [0, 1, 2, 12345])
def test_noon_is_above_morning_and_evening(seed):
    for day in range(30):
        seven, noon, five = (generate_sample(seed, 0, FIRST, T0 + day * 86400 + h * 3600).values["ac_power"]
                             for h in (7, 12, 17))
        assert noon > max(seven, five) and noon > 0, f"day {day}: {seven}, {noon}, {five}"


def test_seed_matters():
    assert any(generate_sample(1, 0, FIRST, t).values != generate_sample(2, 0, FIRST, t).values
               for t in range(T0, T0 + 86400, 60))


def test_same_values_alone_or_in_a_series():
    times = [T0 + i * 3607 for i in range(60)]
    series = [generate_sample(7, 0, FIRST, t) for t in times]
    for t, sample in reversed(list(zip(times, series))):
        assert generate_sample(7, 0, FIRST, t) == sample, f"differs at {t}"


def test_total_counts_from_commissioning_date():
    noon = T0 + 2 * 86400 + 43200
    early = generate_sample(1, 0, FIRST, noon).values
    late = generate_sample(1, 0, date(2026, 1, 3), noon).values
    assert late["total_energy"] == late["daily_energy"] == early["daily_energy"] < early["total_energy"]


@pytest.mark.parametrize("offset", [0, 330, -330])
def test_before_commissioning_date_is_an_error(offset):
    midnight = T0 - offset * 60  # local midnight starting the commissioning date
    assert generate_sample(1, offset, FIRST, midnight).values["total_energy"] == 0
    with pytest.raises(ValueError):
        generate_sample(1, offset, FIRST, midnight - 1)


@pytest.mark.parametrize("offset, want", [
    (0, "2026-01-01T12:00:05+00:00"), (330, "2026-01-01T17:30:05+05:30"),
    (-30, "2026-01-01T11:30:05-00:30"), (840, "2026-01-02T02:00:05+14:00"),
])
def test_local_iso(offset, want):
    assert local_iso(T0 + 43205, offset) == want
