# F-002 Design: logger + inverter simulator (core)

Status: approved by the owner at Gate C. Date: 2026-12-24. Source of truth: `requirements.md` (AC ids below refer to it).

## Architecture

### 1. Summary

A Python package, `simulator/`, run as `python -m simulator`. It uses only the standard library at runtime.

- Every value is a pure function of seed, configuration and timestamp, calculated **with integers only**, so results are
  identical on Windows and Linux ([ADR-001](../../adr/ADR-001-integer-closed-form-value-model.md)).
- A frame is one line of JSON ([ADR-002](../../adr/ADR-002-newline-delimited-json-frame.md)).
- "Send now" is the Enter key, or any line on standard input ([ADR-003](../../adr/ADR-003-send-now-via-stdin.md)).

All electrical limits, curves and register entries are simulator placeholders, not device facts: `⚠ needs verification`.

### 2. Components

```
config file --> config.py ------+
register map -> register_map.py-+--> cli.py --> runner.py --> sender.py --TCP--> listener
                                       |          ^
                      model.py + encoder.py       +-- clock.py (time, Enter key)
```

| File in `simulator/` | Responsibility | Must not know about |
|---|---|---|
| `config.py` | Load and validate settings; defines `ConfigError` | sockets, values |
| `register_map.py`, `register_map.toml` | Load and validate the metric table | sockets, values |
| `model.py` | `generate_sample(...)`: timestamp in, values out | frames, sockets, current time |
| `encoder.py` | Sample to bytes; registry of formats | how values are made or sent |
| `sender.py` | One TCP connection, reconnecting when needed | frame contents |
| `clock.py` | Real time, waiting, the "send now" trigger | everything else |
| `runner.py` | Schedule loop; receives clock, frame maker and sender as arguments | concrete classes |
| `cli.py`, `__main__.py` | Arguments, wiring, messages, exit codes | - |

Tests are flat files, `tests/test_sim_*.py`, matching the repo convention. Shared helpers are `tests/sim_helpers.py` and
`tests/sim_decoder.py`. No change to `tests/conftest.py` is needed, because `python -m pytest` run from the repo root
makes `simulator` importable.

**Dependencies.** Runtime: none beyond Python 3.11+ (`tomllib`). CI uses 3.12. Tests use `pytest`, already listed.
TOML was chosen over YAML because it needs no package and rejects duplicate keys, which PyYAML silently accepts.

**Tenant isolation and API.** There is no HTTP API, login, database or tenant data. The simulator only opens an outgoing
connection and never listens. Only `SIM` serial numbers are accepted. The ingestion service, not this tool, must enforce
which client or vendor may see a logger's data.

### 3. Configuration file

`python -m simulator [--config PATH] [--once]`. Without `--config`, the defaults below apply. They also ship as
`simulator/simulator.example.toml`.

| Key (flat TOML) | Default | Valid values |
|---|---|---|
| `host` | `"127.0.0.1"` | non-empty string without control characters |
| `port` | `19000` (arbitrary) | integer 1 to 65535 |
| `interval_minutes` | `5` | integer 1 to 15 |
| `serial` | `"SIM0000001"` | `SIM` followed by 0 to 29 letters, digits or `-` |
| `seed` | `1` | integer from 0 to 2^63 - 1 |
| `utc_offset` | `"+00:00"` | `±HH:MM`, from `-12:00` to `+14:00` |
| `commissioning_date` | `2026-01-01` | TOML date, 2000-01-01 or later, not after today's local date |
| `format` | `"simple-v1"` | a name in the encoder registry |
| `register_map` | shipped file | path, relative to the config file; network paths (two leading slashes) are refused |

Rules:
- `true` is not an integer, and `5.0` is not an integer.
- An unknown key is an error, so a typo cannot silently fall back to a default.
- Every error names the key. The program then exits with code 2 before opening any connection.
- `127.0.0.1` is used rather than `localhost` so that Windows does not try IPv6 first.

### 4. Register map file

A list of tables, so a duplicate metric can be detected and named. One entry looks like this:

```toml
[[metric]]
name = "ac_power"
unit = "W"
decimals = 0
register = "PLACEHOLDER-01"
status = "⚠ needs verification"
```

| `name` | `unit` | shipped `decimals` | `register` |
|---|---|---|---|
| `ac_power` | `W` | 0 | `PLACEHOLDER-01` |
| `daily_energy` | `kWh` | 3 | `PLACEHOLDER-02` |
| `total_energy` | `kWh` | 3 | `PLACEHOLDER-03` |
| `pv_voltage` | `V` | 1 | `PLACEHOLDER-04` |
| `pv_current` | `A` | 2 | `PLACEHOLDER-05` |
| `grid_voltage` | `V` | 1 | `PLACEHOLDER-06` |
| `grid_frequency` | `Hz` | 2 | `PLACEHOLDER-07` |
| `temperature` | `degC` | 1 | `PLACEHOLDER-08` |

- `decimals` is 0 to 3 and sets the precision sent. `register` and `status` are non-empty strings, checked but not sent.
- `unit` must equal the table above. Changing it would mislabel the value, so it is an error.
- `register` is text on purpose: a placeholder must never look like a real address.

### 5. Value model

Interface, which later refinement must keep:

```python
@dataclass(frozen=True)
class Sample:
    timestamp: int             # whole seconds since 1970-01-01 UTC
    utc_offset_minutes: int
    values: dict[str, int]     # metric name -> value in thousandths of its unit
    quality: str = "good"

def generate_sample(seed: int, utc_offset_minutes: int, commissioning_date: date, timestamp: int) -> Sample
```

**Integers only.** No `float`, `math`, `random`, `hash()` or `/` in `model.py`; use `//`. Python integers behave the same
on every platform, so there are no rounding or maths-library differences to manage.

**Seeded numbers.** `draw(seed, label, index, n)` returns 0 to n-1: take SHA-256 of the ASCII text
`"{seed}|{label}|{index}"`, read the first 8 bytes as a big-endian integer, then take it modulo `n`.

**Time.** `local = timestamp + utc_offset_minutes*60`; `day = local // 86400`; `s = local % 86400`; `minute = local // 60`.
Daylight is `21600 <= s < 64800`. Let `L = 43200` and `x = min(max(s - 21600, 0), L)`.

| Quantity | Formula | Internal unit |
|---|---|---|
| Peak of the day `K` | `3500 + draw(seed, "peak", day, 1501)` | W |
| Power `P` | `K*4*x*(L-x) // (L*L)` | W |
| Daily energy `E` | `K*2*x*x*(3*L-2*x) // (3*L*L*3600)` | Wh |
| Total energy | `E` + the sum of `8*K` for each day from commissioning up to yesterday | Wh |
| PV voltage `V` | day: `3600 + draw(seed, "pv_v", minute, 201)`; night: 0 | 0.1 V |
| PV current | `ceil(P*100000 / (97*V))` in integers; 0 when `P` is 0 (assumes 97% efficiency) | 0.01 A |
| Grid voltage | `2250 + draw(seed, "grid_v", minute, 101)` | 0.1 V |
| Grid frequency | `4990 + draw(seed, "grid_f", minute, 21)` | 0.01 Hz |
| Temperature | `200 + P*250//5000 + draw(seed, "temp", minute, 11)` | 0.1 °C |

To get thousandths, multiply W by 1000, Wh by 1, 0.1 units by 100 and 0.01 units by 10.

Why this meets the hard criteria:
- **Energy agrees with power (AC-3.11).** `E` is the exact integral of the power curve, not a running sum. A full day is
  exactly `8*K` Wh, so daily and total energy always rise by the same number of Wh.
- **Total energy survives restarts (AC-3.10).** It counts from `commissioning_date`, a fixed config value. No state file
  is needed. Changing the seed, offset or commissioning date defines a different simulated site, so its total differs.
- **The seed matters (AC-3.2).** It changes each day's peak and four values every minute. This is small synthetic variation,
  not weather modelling (A6).
- **Power never exceeds V x I (AC-3.7).** Current is rounded up. The highest possible current is 14.32 A.

Hand-checked vectors with `K = 4000`:

| Local time | `x` | `P` (W) | `E` (Wh) |
|---|---|---|---|
| 06:00 | 0 | 0 | 0 |
| 07:00 | 3600 | 1222 | 629 |
| 12:00 | 21600 | 4000 | 16000 |
| 17:00 | 39600 | 1222 | 31370 |
| 18:00 and later | 43200 | 0 | 32000 |

**May be tuned** by the iot-data-engineer: the constants, the ranges, the voltage and temperature formulas, and the curve
if its exact integral is supplied too. **Must stay:** the signature, integer-only arithmetic, dependence on nothing but the
arguments, and all US-3 criteria. Tuning after step 10 means regenerating the stored expected values.

### 6. Frame format `simple-v1`

This section is the format document for AC-4.1. It is provisional until DIGI SIDL's ingestion contract exists (Q2).

**Stream framing.** One frame is one JSON object on one line, ended by a single byte `0x0A`. All bytes are ASCII, and no
`0x0A` or `0x0D` occurs inside a frame. A frame is at most 4096 bytes including the ending. A receiver collects bytes until
`0x0A`, however they are split. If the connection closes first, it discards the incomplete remainder. No reply is sent.

Example (illustrative values; on the wire this is one line without spaces):

```json
{"format":"simple-v1","logger_id":"SIM0000001","samples":[
 {"timestamp":"2026-06-01T12:00:00+05:30","quality":"good","metrics":{
  "ac_power":{"raw":4000,"decimals":0,"unit":"W"},
  "daily_energy":{"raw":16000,"decimals":3,"unit":"kWh"},
  "total_energy":{"raw":5132000,"decimals":3,"unit":"kWh"},
  "pv_voltage":{"raw":3700,"decimals":1,"unit":"V"},
  "pv_current":{"raw":1115,"decimals":2,"unit":"A"},
  "grid_voltage":{"raw":2305,"decimals":1,"unit":"V"},
  "grid_frequency":{"raw":5001,"decimals":2,"unit":"Hz"},
  "temperature":{"raw":405,"decimals":1,"unit":"degC"}}}]}
```

| Field | Type | Meaning |
|---|---|---|
| `format` | string | Always `simple-v1`. An incompatible change needs a new name. |
| `logger_id` | string | Serial number, always starting with `SIM` |
| `samples` | array | The batch. This version sends exactly one; decoders must accept one or more. |
| `timestamp` | string | Local time as `YYYY-MM-DDTHH:MM:SS±HH:MM`. UTC is written `+00:00`, never `Z`. |
| `quality` | string | Always `good` in this version |
| `metrics` | object | All eight metrics from section 4, keyed by name |
| `raw`, `decimals` | integers | The value is `raw / 10^decimals`; for example, 2305 with 1 decimal is 230.5 |
| `unit` | string | Unit from section 4 |

The encoder writes fields in the order shown, with metrics in the order of the section 4 table. Decoders must not rely on
order and must ignore unknown fields. `raw = thousandths // 10**(3 - decimals)`, which rounds down.

**Adding a format.** `ENCODERS` maps a name to a function `(serial, samples, register_map) -> bytes`. A new format is a new
function and one registry entry, with no change to the model, runner or sender.

### 7. Schedule, sending and failures

- The first send is at startup, time `start`. Scheduled sends are at `start + k*interval` and are stamped with that exact
  time. "Send now" is stamped with the current whole second and does not move the schedule.
- If the computer slept through several due times, only the latest is sent. There is no backfill.
- The connection is opened at the first send and kept open. Before each send, the sender checks whether the listener has
  closed it, and reconnects if so. Any bytes received are discarded (A2).
- If connecting or sending fails (5-second timeout), the sender closes the socket and the sample is dropped. Nothing is resent.
- **Known limit:** TCP can accept bytes just as the other side disappears, so such a frame can be lost without a report.
  Detecting this needs an acknowledgement, which A2 excludes.

| Situation | Output | Exit code |
|---|---|---|
| Frame sent | stdout: `sent time=<timestamp>` | - (0 with `--once`) |
| Send failed | stderr: `send failed target=<host>:<port> time=<timestamp> reason=<error type>` | keeps running (1 with `--once`) |
| Bad configuration | stderr: `error: <key>: <reason>` | 2 |
| Ctrl+C | closes the connection, no trace | 0 |

Messages are ASCII, because some Windows consoles cannot print `⚠`.

### 8. Test approach

`FakeClock` holds a list of "send now" times and an end time. `wait_until` jumps straight to the next event, and raises
`KeyboardInterrupt` at the end time, so no test waits real minutes. `RecordingSender` stores frames instead of sending them.
Socket tests use a localhost listener on a free port chosen by the system.

## Build order for the developer

Each step stands alone. Write the test first, then the code, then run `python -m pytest -q`. Read only this step and the
sections it names. Start each module with `from __future__ import annotations`. Test files are `tests/test_sim_<name>.py`.

**Step 1: `simulator/config.py`** (also an empty `simulator/__init__.py`; section 3). Test: `config`.
- `class ConfigError(ValueError)`; frozen dataclass `Config` with the section 3 keys, except that `utc_offset` becomes
  `utc_offset_minutes: int` and `register_map` becomes `register_map_path: Path`.
- `parse_config(data: dict, base_dir: Path) -> Config` and `load_config(path: Path | None) -> Config`; `None` gives defaults.
- Edge cases: use `type(v) is int` so `True` fails; `type(v) is date` so a datetime fails; `re.fullmatch` for the serial;
  a missing file, bad TOML or non-UTF-8 file raises `ConfigError`; `"-05:30"` is -330 minutes.
- Covers AC-1.1, 1.2, 1.3, 1.5, 1.6, 1.7.

**Step 2: `simulator/register_map.py` and `register_map.toml`** (section 4). Test: `register_map`.
- `METRIC_UNITS: dict[str, str]` in table order; frozen dataclass `MetricEntry(name, unit, decimals, register, status)`.
- `load_register_map(path: Path) -> dict[str, MetricEntry]`, returned in `METRIC_UNITS` order whatever the file order.
- Edge cases: missing, duplicate or unknown metric names the metric in a `ConfigError`; open the file in binary mode.
- Covers AC-4.5, 4.6.

**Step 3: `simulator/model.py`, power and energy** (section 5). Test: `model_energy`.
- `draw(seed: int, label: str, index: int, n: int) -> int`, `day_peak_w(seed: int, day: int) -> int`,
  `power_w(peak_w: int, s: int) -> int`, `daily_energy_wh(peak_w: int, s: int) -> int`,
  `energy_before_day_wh(seed: int, first_day: int, day: int) -> int` (loop over days, with `functools.lru_cache`).
- Test the five vectors in section 5. `energy_before_day_wh` is 0 when `day == first_day`.

**Step 4: `simulator/model.py`, full sample** (section 5). Test: `model_sample`.
- `Sample`, `generate_sample` as in section 5, and `local_iso(timestamp: int, utc_offset_minutes: int) -> str`.
- `first_day = (commissioning_date - date(1970, 1, 1)).days`. If `day < first_day`, raise `ValueError`.
- Test seeds 0, 1, 2 and 12345, every minute for 3 days, against the limits in `requirements.md`; include an offset of
  `+05:30`; compare a sample generated alone with the same sample generated in a series.
- Covers AC-3.2 to 3.11.

**Step 5: `simulator/encoder.py`** (section 6). Helper `tests/sim_decoder.py`; test: `encoder`.
- `encode_simple_v1(serial: str, samples: list[Sample], register_map: dict[str, MetricEntry]) -> bytes`; `ENCODERS`;
  `get_encoder(name: str)` raises `ConfigError` naming `format` when unknown.
- Use `json.dumps(obj, separators=(",", ":"), ensure_ascii=True)`, then encode as ASCII and add `b"\n"`.
- `Decoder.feed(data: bytes) -> list[dict]` in the helper must import nothing from `simulator`. Test two frames fed one
  byte at a time.
- Covers AC-4.1, 4.2.

**Step 6: `simulator/sender.py`** (section 7). `LocalListener` in `tests/sim_helpers.py`; test: `sender`.
- `class SendError(Exception)`; `class TcpSender(host: str, port: int, timeout_s: float = 5.0)` with
  `send(frame: bytes) -> None` (raises `SendError`) and `close() -> None` (safe to call twice).
- Closed check: set non-blocking and call `recv(4096)`. `b""` or `OSError` means closed; `BlockingIOError` means open (catch it
  first, because it is an `OSError`); other bytes are discarded and read again, at most 64 times. Then restore the timeout.
- Convert `OSError` and `UnicodeError` (bad host name) to `SendError(type(exc).__name__)`.
- A refused connection can take about 2 seconds on Windows, so keep such tests few.
- Covers AC-1.4, 5.3.

**Step 7: `simulator/runner.py`** (section 7). Add `FakeClock` and `RecordingSender` to the helpers; test: `runner`.
- `run(clock, make_frame: Callable[[int], bytes], sender, interval_s: int, report: Callable[[int, str | None], None],
  once: bool = False) -> int`. `report(timestamp, None)` means sent; a string is the failure reason.
- Clock interface: `now() -> int` and `wait_until(deadline: int) -> str`, returning `"due"` or `"send_now"`.
- On `"due"`: `k = (clock.now() - start) // interval_s`, send for `start + k*interval_s`, next deadline one interval later.
- `KeyboardInterrupt` returns 0; `finally` always calls `sender.close()`. `once` returns 0 or 1 after one send.
- Covers AC-2.1, 2.2, 2.3, 5.1, 5.2, 7.1, 7.2, 7.3 at unit level.

**Step 8: `simulator/clock.py`** (ADR-003). Test: `clock`.
- `SystemClock` with `now`, `wait_until` and `trigger_send_now() -> None`, which adds to a `queue.Queue`.
- `wait_until`: return `"due"` if the deadline has passed; otherwise `queue.get(timeout=min(remaining, 0.5))` in a loop. The
  short timeout matters: on Windows a long queue wait does not react to Ctrl+C.
- `start_stdin_trigger(clock, stream=None) -> threading.Thread`: a daemon thread that triggers once per line and ends
  quietly at end of input or on `OSError`/`ValueError`. The default stream is `open(0, "rb", buffering=0, closefd=False)`,
  opened inside the thread. Do not read `sys.stdin`: a blocked buffered read can crash Python at exit.
- Test with `io.BytesIO(b"\n\n")`, which gives two triggers.

**Step 9: `simulator/cli.py` and `__main__.py`** (sections 3 and 7), plus `simulator.example.toml`. Test: `cli`.
- `main(argv: list[str] | None = None) -> int`. Order: load config, register map and encoder; check the commissioning date
  against the clock; only then create the sender and call `run`. Start the stdin thread only without `--once`.
- `ConfigError` prints one line and returns 2. Print with `flush=True`. `__main__.py` is `sys.exit(main())`.
- Test that a listener receives nothing for each invalid config, and that the example file equals the defaults.
- Covers AC-1.3, 1.7, 4.3, 4.4, 4.6, 4.7, 7.1, 7.2.

**Step 10: end-to-end and stored values.** Tests only: `test_sim_e2e.py`, `test_sim_golden.py`.
- Start `python -m simulator` as a subprocess, write `b"\n"` to its input, and expect two frames. On Linux, also send
  `SIGINT` with input still open and expect exit code 0 and empty stderr. Use a 20-second limit and always kill the process.
- Stored values: seed 1, default config, four fixed times; store the integers and the SHA-256 of each frame as Python
  literals. Generate them once, after steps 3 and 4 pass, and check that both systems agree.
- Covers AC-3.1, 6.1, 6.3, and AC-2.2 and 7.3 end to end.

**After the build (devops-engineer, needs owner approval):** `agents-lint.yml` already runs the tests on Ubuntu. Only a
Windows job running `python -m pytest -q` is new. **QA:** try Ctrl+C and Enter by hand in a Windows console, because CI
cannot reliably simulate them there. `⚠ needs verification` until then.

## Traceability

| AC | Component | Test type (step) |
|---|---|---|
| 1.1, 1.2, 1.5, 1.6 | config | unit (1) |
| 1.3, 1.7 | config, cli | unit (1), integration: nothing sent (9) |
| 1.4 | sender | localhost socket (6) |
| 2.1, 2.3 | runner | unit, fake clock (7) |
| 2.2 | runner, clock | unit (7, 8), subprocess (10) |
| 3.1 | model, encoder | two separate processes compared (10) |
| 3.2, 3.3, 3.4, 3.5, 3.6, 3.7, 3.8, 3.9, 3.10, 3.11 | model | unit over several seeds (4); 3.11 vectors (3) |
| 4.1, 4.2 | encoder | unit with independent decoder (5) |
| 4.3 | encoder, cli | integration, test encoder added to the registry (9) |
| 4.4 | encoder, cli | integration: nothing sent (9) |
| 4.5 | register map file | unit on the shipped file (2) |
| 4.6 | register_map, cli | unit (2), integration: nothing sent (9) |
| 4.7 | register_map, cli | integration: change `decimals`, run twice (9) |
| 5.1, 5.2 | runner, sender | unit with failing sender (7), localhost socket (6) |
| 5.3 | sender | localhost socket: close, then accept again (6) |
| 6.1 | all | full suite on Windows |
| 6.2 | CI | existing Ubuntu job; proposed Windows job |
| 6.3 | model, encoder | stored values on both systems (10) |
| 7.1, 7.2 | runner, cli | unit (7), integration (9) |
| 7.3 | runner, clock | unit (7), Linux subprocess (10), manual on Windows |

## Deferred work this does not block

- **Several loggers:** the model takes its seed as an argument, and nothing is stored globally except a cache keyed by seed.
- **Faults:** `quality` is already in the sample and the frame.
- **V5 frames:** a new encoder. If that protocol needs replies, the sender would need to change. `⚠ needs verification`.
