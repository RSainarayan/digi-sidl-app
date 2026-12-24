"""F-002 step 5: frame format simple-v1 (design.md section 6; AC-4.1, 4.2)."""

from __future__ import annotations

import dataclasses
from datetime import date
from pathlib import Path

import pytest
from sim_decoder import Decoder

import simulator.encoder
from simulator.config import ConfigError
from simulator.encoder import ENCODERS, encode_simple_v1, get_encoder
from simulator.model import Sample, generate_sample
from simulator.register_map import load_register_map

REGISTERS = load_register_map(Path(simulator.encoder.__file__).with_name("register_map.toml"))
VALUES = {  # thousandths, deliberately not in frame order
    "temperature": 40599, "ac_power": 4000999, "daily_energy": 16000, "total_energy": 5132000,
    "pv_voltage": 370000, "pv_current": 11159, "grid_voltage": 230500, "grid_frequency": 50019,
}
SAMPLE = Sample(1780295400, 330, VALUES)  # 2026-06-01T12:00:00+05:30
EXPECTED = (
    b'{"format":"simple-v1","logger_id":"SIM0000001","samples":['
    b'{"timestamp":"2026-06-01T12:00:00+05:30","quality":"good","metrics":{'
    b'"ac_power":{"raw":4000,"decimals":0,"unit":"W"},'
    b'"daily_energy":{"raw":16000,"decimals":3,"unit":"kWh"},'
    b'"total_energy":{"raw":5132000,"decimals":3,"unit":"kWh"},'
    b'"pv_voltage":{"raw":3700,"decimals":1,"unit":"V"},'
    b'"pv_current":{"raw":1115,"decimals":2,"unit":"A"},'
    b'"grid_voltage":{"raw":2305,"decimals":1,"unit":"V"},'
    b'"grid_frequency":{"raw":5001,"decimals":2,"unit":"Hz"},'
    b'"temperature":{"raw":405,"decimals":1,"unit":"degC"}}}]}\n'
)


def test_exact_bytes():
    assert encode_simple_v1("SIM0000001", [SAMPLE], REGISTERS) == EXPECTED


def test_batch_quality_and_changed_decimals():
    registers = dict(REGISTERS, pv_current=dataclasses.replace(REGISTERS["pv_current"], decimals=0))
    second = dataclasses.replace(SAMPLE, utc_offset_minutes=0, quality="other")
    [frame] = Decoder().feed(encode_simple_v1("SIM-2", [SAMPLE, second], registers))
    assert frame["logger_id"] == "SIM-2"
    assert [s["timestamp"] for s in frame["samples"]] == ["2026-06-01T12:00:00+05:30", "2026-06-01T06:30:00+00:00"]
    assert [s["quality"] for s in frame["samples"]] == ["good", "other"]
    assert frame["samples"][1]["metrics"]["pv_current"] == {"raw": 11, "decimals": 0, "unit": "A"}


def test_two_frames_one_byte_at_a_time():
    samples = [generate_sample(1, 330, date(2026, 1, 1), t) for t in (1780295400, 1780295700)]
    frames = [encode_simple_v1("SIM" + "a" * 29, [s], REGISTERS) for s in samples]
    stream = b"".join(frames)
    assert stream.count(b"\n") == 2 and max(map(len, frames)) <= 4096
    decoder = Decoder()
    decoded = [f for i in range(len(stream)) for f in decoder.feed(stream[i:i + 1])]
    assert len(decoded) == 2
    for sample, frame in zip(samples, decoded):
        assert frame["format"] == "simple-v1"
        [got] = frame["samples"]
        for name, value in sample.values.items():
            metric = got["metrics"][name]
            assert metric["raw"] == value // 10 ** (3 - metric["decimals"]), name


def test_decoder_keeps_an_incomplete_frame():
    decoder = Decoder()
    assert decoder.feed(EXPECTED[:-1]) == []
    assert len(decoder.feed(b"\n")) == 1


def test_registry(monkeypatch):
    assert ENCODERS["simple-v1"] is encode_simple_v1
    assert get_encoder("simple-v1") is encode_simple_v1

    def other(serial, samples, register_map):
        return b"other"

    monkeypatch.setitem(ENCODERS, "other-v9", other)
    assert get_encoder("other-v9") is other


@pytest.mark.parametrize("name", ["simple-v2", "", "SIMPLE-V1"])
def test_unknown_format(name):
    with pytest.raises(ConfigError, match="format"):
        get_encoder(name)
