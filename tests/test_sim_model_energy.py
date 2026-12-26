"""F-002 step 3: seeded numbers, power and energy (design.md section 5; AC-3.11)."""

from __future__ import annotations

import pytest

from simulator.model import daily_energy_wh, day_peak_w, draw, energy_before_day_wh, power_w

DAY0 = 20454  # 2026-01-01 as days since 1970-01-01

DRAWS = [  # seed, label, index, n, expected: SHA-256 of "seed|label|index", first 8 bytes big-endian, % n
    (1, "peak", 0, 1501, 40),
    (1, "peak", 20454, 1501, 804),
    (2, "peak", 20454, 1501, 666),
    (1, "pv_v", 100, 201, 0),
    (12345, "temp", 29446560, 11, 3),
    (0, "grid_f", 7, 21, 3),
]


@pytest.mark.parametrize("seed, label, index, n, want", DRAWS, ids=[f"{d[0]}-{d[1]}-{d[2]}" for d in DRAWS])
def test_draw(seed, label, index, n, want):
    assert draw(seed, label, index, n) == want


def test_day_peak():
    assert day_peak_w(1, 20454) == 3500 + 804
    assert day_peak_w(2, 20454) == 3500 + 666
    peaks = [day_peak_w(1, day) for day in range(DAY0, DAY0 + 200)]
    assert 3500 <= min(peaks) and max(peaks) <= 5000
    assert len(set(peaks)) > 100, "the peak must change from day to day"


VECTORS = [  # s = seconds after local midnight, power W, energy Wh, all for a 4000 W peak
    (0, 0, 0), (21599, 0, 0), (21600, 0, 0), (25200, 1222, 629), (43200, 4000, 16000),
    (61200, 1222, 31370), (64800, 0, 32000), (86399, 0, 32000),
]


@pytest.mark.parametrize("s, power, energy", VECTORS, ids=[f"s={v[0]}" for v in VECTORS])
def test_vectors(s, power, energy):
    got = power_w(4000, s), daily_energy_wh(4000, s)
    assert got == (power, energy), f"s={s}: (power, energy) is {got}, want {(power, energy)}"
    assert all(type(v) is int for v in got), "integers only, use // and not /"


@pytest.mark.parametrize("peak", [3500, 4321, 5000])
def test_energy_follows_power(peak):
    before = 0
    for s in range(0, 86400, 60):
        energy = daily_energy_wh(peak, s)
        limit = peak * 60 // 3600 + 1  # most that one minute can add
        assert 0 <= energy - before <= limit, f"s={s}: energy went from {before} to {energy}"
        before = energy
    assert before == 8 * peak


def total(seed, first_day, day):
    return sum(8 * day_peak_w(seed, d) for d in range(first_day, day))


def test_energy_before_day():
    assert energy_before_day_wh(1, DAY0, DAY0) == 0
    assert energy_before_day_wh(1, DAY0, DAY0 + 1) == 8 * 4304
    for seed, first_day, day in [(1, DAY0, DAY0 + 30), (2, DAY0, DAY0 + 30), (1, DAY0 + 10, DAY0 + 30)]:
        assert energy_before_day_wh(seed, first_day, day) == total(seed, first_day, day), (seed, first_day, day)


def test_energy_before_day_over_many_years():
    first_day = 10957  # 2000-01-01: must loop, deep recursion would fail
    assert energy_before_day_wh(3, first_day, DAY0) == total(3, first_day, DAY0)
