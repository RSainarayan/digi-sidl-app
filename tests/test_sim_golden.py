"""Stored values (AC-6.3): seed 1, default configuration. Regenerate only if the value model is tuned on purpose.
The last row was also reproduced without simulator/ (bash and sha256sum, design sections 5 and 6)."""

from __future__ import annotations

import hashlib

import pytest

from simulator.config import load_config
from simulator.encoder import encode_simple_v1
from simulator.model import generate_sample
from simulator.register_map import METRIC_UNITS, load_register_map

# timestamp, values in thousandths (section 4 table order), SHA-256 of the frame
GOLDEN = [
    (1767232800,  # 2026-01-01 02:00 UTC, night
     [0, 0, 0, 0, 0, 230700, 50060, 20000],
     "cec7cbcac1dfa17f84ce11e875713c3ab5f136d4da7f72a6ce79de401393a07c"),
    (1767337200,  # 2026-01-02 07:00, morning
     [1283000, 661, 35093, 371600, 3560, 228400, 50030, 26900],
     "5e98c8ef8c18b48fb68a67b7383115cb4351cd4506efa71f9be66d719b8b5e94"),
    (1767441600,  # 2026-01-03 12:00, noon
     [3703000, 14812, 82860, 377600, 10110, 226300, 50000, 38800],
     "dd421e26ecc1f15cc6c09d15bdd27e130484d537b78cea358563ba58f174a24c"),
    (1784129400,  # 2026-07-15 15:30, months after commissioning
     [2623000, 28241, 6644577, 367000, 7370, 234000, 50080, 33300],
     "0e54fe7384caad48e027635b7beaf28ba9db92cf1c05716d1cb619a1f92f6fc1"),
]


@pytest.mark.parametrize("timestamp, values, digest", GOLDEN, ids=["night", "morning", "noon", "july"])
def test_stored_values(timestamp, values, digest):
    config = load_config(None)
    sample = generate_sample(config.seed, config.utc_offset_minutes, config.commissioning_date, timestamp)
    assert sample.values == dict(zip(METRIC_UNITS, values)), "values changed"
    frame = encode_simple_v1(config.serial, [sample], load_register_map(config.register_map_path))
    assert hashlib.sha256(frame).hexdigest() == digest, "frame bytes changed"
