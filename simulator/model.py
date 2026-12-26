from __future__ import annotations
import dataclasses
import hashlib
import functools
from datetime import date, datetime, timezone, timedelta

L = 43200


def draw(seed: int, label: str, index: int, n: int) -> int:
    return int.from_bytes(hashlib.sha256(f"{seed}|{label}|{index}".encode("ascii")).digest()[:8], "big") % n


def day_peak_w(seed: int, day: int) -> int:
    return 3500 + draw(seed, "peak", day, 1501)


@functools.lru_cache(maxsize=None)
def energy_before_day_wh(seed: int, first_day: int, day: int) -> int:
    return sum(8 * day_peak_w(seed, d) for d in range(first_day, day))


def power_w(peak_w: int, s: int) -> int:
    x = min(max(s - 21600, 0), L)
    return peak_w * 4 * x * (L - x) // (L * L)


def daily_energy_wh(peak_w: int, s: int) -> int:
    T = 21600
    x = min(max(s - 21600, 0), L)
    # From spec table: K*2*x*x*(3*L-2*x) // (3*L*L*3600)
    return peak_w * 2 * x * x * (3 * L - 2 * x) // (L * L * 10800)


@dataclasses.dataclass(frozen=True)
class Sample:
    timestamp: int
    utc_offset_minutes: int
    values: dict[str, int]
    quality: str = "good"


def local_iso(timestamp: int, utc_offset_minutes: int) -> str:
    # timestamp is seconds since epoch in UTC
    # The same instant expressed with different timezone offsets shows different clock times
    # For a given UTC timestamp, the local ISO format shows what the clock reads in that offset
    tz = timezone(timedelta(minutes=utc_offset_minutes))
    # Create datetime aware of UTC then convert to target timezone representation
    dt_utc = datetime.fromtimestamp(timestamp, tz=timezone.utc)
    dt_local = dt_utc.astimezone(tz) if utc_offset_minutes != 0 else dt_utc.replace(tzinfo=timezone.utc)
    return dt_local.isoformat()


def generate_sample(
    seed: int,
    utc_offset_minutes: int,
    commissioning_date: date,
    timestamp: int
) -> Sample:
    local = timestamp + utc_offset_minutes * 60
    day = local // 86400
    s = local % 86400
    minute = local // 60
    first_day = (commissioning_date - date(1970, 1, 1)).days

    if day < first_day:
        raise ValueError("timestamp before commissioning_date")

    k = day_peak_w(seed, day)
    p = power_w(k, s)
    e = daily_energy_wh(k, s)

    # PV voltage in 0.1 V: daylight only
    if 21600 <= s < 64800:
        v = 3600 + draw(seed, "pv_v", minute, 201)
    else:
        v = 0

    # PV current: 0 if p == 0, else ceil(p * 100000 / (97 * v))
    if p == 0 or v == 0:
        i = 0
    else:
        i = -(-p * 100000 // (97 * v))

    # Grid voltage in 0.1 V
    grid_v = 2250 + draw(seed, "grid_v", minute, 101)

    # Grid frequency in 0.01 Hz
    grid_f = 4990 + draw(seed, "grid_f", minute, 21)

    # Temperature in 0.1 °C
    temp = 200 + p * 250 // 5000 + draw(seed, "temp", minute, 11)

    # Total energy: daily_energy + accumulated from commissioning up to yesterday
    total_e = e + energy_before_day_wh(seed, first_day, day)

    values = {
        "ac_power": p * 1000,               # W -> thousandths of W
        "daily_energy": e,                   # Wh stays as is
        "total_energy": total_e,             # Wh stays as is
        "pv_voltage": v * 100,              # 0.1 V -> hundredths (for thousandths scale)
        "pv_current": i * 10,               # 0.01 A -> tenths (for thousandths scale)
        "grid_voltage": grid_v * 100,       # 0.1 V -> hundredths
        "grid_frequency": grid_f * 10,      # 0.01 Hz -> tenths
        "temperature": temp * 100,          # 0.1 °C -> hundredths
    }

    return Sample(timestamp=timestamp, utc_offset_minutes=utc_offset_minutes,
                  values=values, quality="good")