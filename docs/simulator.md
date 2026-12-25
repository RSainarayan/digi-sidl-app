# Logger and inverter simulator

The simulator pretends to be one data logger with one inverter behind it. It sends made-up but repeatable
readings over TCP, so DIGI SIDL can be built and tested without real hardware. It only makes outgoing
connections; it never listens for anything.

Design detail: [F-002 design](sdlc/features/F-002-logger-inverter-simulator/design.md).

## Quick start

You need Python 3.11 or later. Nothing else needs to be installed. Run the commands from the repository root.

1. **Terminal 1:** save the [example listener](#example-listener) as `listener.py` and run `python listener.py`.
   It prints `Listening on 127.0.0.1:19000 (Ctrl+C to stop)`.
2. **Terminal 2:** run `python -m simulator`. It sends one frame straight away and prints a line such as
   `sent time=2026-12-25T10:00:00+00:00`. The time is the simulator's current time, so yours will differ.
3. **Terminal 1** now prints one line per frame received: the reading's timestamp, the AC power value and the unit `W`.

Start the listener first. If the simulator starts first, it prints a `send failed` line and tries
again at its next scheduled send. Press Ctrl+C in a terminal to stop the program running in it.

## Example listener

Save this as `listener.py`. It uses only the standard library.

```python
import json
import signal
import socket

signal.signal(signal.SIGINT, signal.SIG_DFL)  # so that Ctrl+C always stops it, also on Windows

with socket.create_server(("127.0.0.1", 19000)) as server:
    print("Listening on 127.0.0.1:19000 (Ctrl+C to stop)")
    while True:
        connection, _ = server.accept()
        with connection, connection.makefile("rb") as frames:
            try:
                for line in frames:
                    sample = json.loads(line)["samples"][0]
                    power = sample["metrics"]["ac_power"]
                    print(sample["timestamp"], power["raw"] / 10 ** power["decimals"], power["unit"])
            except ConnectionError:
                pass  # the simulator was stopped; wait for the next connection
```

Each frame is one line of JSON. Every value comes with a `raw` integer, a `decimals` count and a `unit`.
To get the real value, divide `raw` by 10 to the power of `decimals`. For example, `raw` 2305 with `decimals` 1
is 230.5. With `decimals` 0, `raw` is already the value.

## Using it

- With no options, the simulator sends once at startup and then every 5 minutes (`interval_minutes`).
- Press **Enter** to send one more reading now. This does not move the 5-minute schedule.
- Press **Ctrl+C** to stop. The program closes its connection and exits with code 0.
- `--once` sends one frame and exits.
- `--config PATH` reads settings from a file.

The connection is opened at the first send and kept open. If the listener closes it, the simulator reconnects
before the next send.

| Exit code | Meaning |
|---|---|
| 0 | Success, or stopped with Ctrl+C |
| 1 | A failed send, with `--once` only (without `--once` the program keeps running) |
| 2 | A bad setting; nothing is sent |

## Settings

The program uses the defaults below unless a settings file is given with `--config`.

| Key | Default | Allowed values |
|---|---|---|
| `host` | `"127.0.0.1"` | Non-empty text, no control characters. 127.0.0.1 is used rather than `localhost` so Windows does not try IPv6 first |
| `port` | `19000` | Whole number, 1 to 65535 |
| `interval_minutes` | `5` | Whole number, 1 to 15 |
| `serial` | `"SIM0000001"` | `SIM` followed by 0 to 29 letters, digits or `-` |
| `seed` | `1` | Whole number, 0 to 9223372036854775807 |
| `utc_offset` | `"+00:00"` | `+HH:MM` or `-HH:MM`, from -12:00 to +14:00 |
| `commissioning_date` | `2026-01-01` | TOML date, from 2000-01-01, not after today's local date |
| `format` | `"simple-v1"` | A format name the program knows. The documented one is `simple-v1` |
| `register_map` | the shipped `simulator/register_map.toml` | Path, relative to the settings file's folder. Network paths are refused |

Rules:

- An unknown key is an error, so a typo cannot silently fall back to a default.
- A bad setting gives a one-line error that names it, and the program exits with code 2 before it connects.
- `true` is not a whole number, and `5.0` is not a whole number.
- `seed`, `utc_offset` and `commissioning_date` define the simulated site. Changing one gives different readings.

To use the example file, copy `simulator/simulator.example.toml`, edit the copy, and pass it in:

```
python -m simulator --config my-site.toml
```

The example file lists every key with its default value, except `register_map`, which is shown as a comment.

## If something goes wrong

- **`send failed target=127.0.0.1:19000 time=... reason=ConnectionRefusedError`** means nothing is listening
  on that host and port. The simulator keeps running and tries again at the next send. The failed reading is
  not sent again, so it is lost. Start the listener, and check that `host` and `port` match it.
- **`error: ...`** means a setting is wrong, for example `error: Invalid port value: 0`, or the settings file cannot be
  read. The program exits with code 2. Fix the setting or file named in the message.
- With `--once`, a failed send exits with code 1 instead of continuing.

## What the readings look like

- Local time is the time at `utc_offset`.
- Power is zero from 18:00 to 06:00 local time.
- From 06:00 power rises to a peak near noon, then falls back to zero at 18:00. The height of the peak changes
  from day to day with the seed.
- The same seed, settings and time always give the same readings.
- The values are synthetic variation for testing, not weather or device behaviour.

## Limits

- The register names in `simulator/register_map.toml` are placeholders. **⚠ needs verification.** They are not from a real inverter.
- The value ranges are placeholders, not device specifications. **⚠ needs verification.**
- The connection is plain TCP, with no encryption and no login. Use made-up data only.
- One logger and one inverter. No simulated faults. No Solarman V5 frames yet.
- Lowering `decimals` for PV voltage or current in the register map can make the sent AC power look slightly
  higher than voltage times current, because values are rounded down.
- The frame format allows frames up to 4096 bytes, but the encoder does not check this. The command always
  sends one sample, about 540 bytes.
- A frame can be lost without any message if the listener disappears at the moment of sending.
- Every serial number the simulator accepts starts with `SIM`.

## Running the tests

From the repository root:

```
pip install -r requirements-dev.txt
python -m pytest -q
```
