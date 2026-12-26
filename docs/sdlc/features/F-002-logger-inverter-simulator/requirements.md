# F-002 Requirements: logger + inverter simulator (core)

Status: draft for Gate B. Scope: owner decision of 2026-12-24 ("core simulator first") in `plan.md`.

## Problem

DIGI SIDL has to receive and analyse inverter data, but there is no verified way to get data from real hardware: the
inverter model and register map are unknown, and DIGI SIDL's ingestion contract does not exist yet (F-001 gap G10).
Without a stand-in data source, ingestion cannot be built or tested repeatably. This feature is a command-line program
that pretends to be ONE stick data logger plus the ONE inverter behind it, and pushes synthetic samples over TCP.

- **Target users:** DIGI SIDL developers, and QA/CI.
- **Prior art:** F-001 research recommends "simulator first" (option T0), emitting to DIGI SIDL's own ingestion
  contract. That work is on an unmerged branch and was not re-checked here.
- **Constraints:** runs on Windows and in CI; unit tests run with `python -m pytest -q`.

## Goals

1. A developer can get a first decodable sample on a localhost listener with one command.
2. The same seed, configuration and time range give identical output, on Windows and in CI.
3. Every P0 acceptance criterion is covered by a passing automated test, with no real-minute waits and no network beyond
   localhost.
4. Another frame format can be added later without changing how values are simulated or sent.

## Non-Goals

| Non-Goal | Reason |
|---|---|
| Multiple loggers | Deferred (owner, 2026-12-24) |
| Injectable faults / offline simulation | Deferred. Handling a real send failure is still in scope (US-5) |
| Solarman V5-style frames and V5 research | Deferred |
| Connection to a real logger or inverter | Out of scope; this is a stand-in |
| Cloud deployment, dashboards | Out of scope |
| RS485 hardware emulation | Out of scope |
| The ingestion service or contract itself | Separate work (G10) |

## Roles and data isolation

Stories use "developer" and "QA engineer" because they are the direct users; vendors and clients benefit only
indirectly, through a tested DIGI SIDL. Every story therefore serves **both** roles indirectly.

The simulator holds no vendor or client data, so there is nothing one client could see about another. It uses only an
obviously fake serial number, and never real serial numbers, passwords or credentials.

## User stories

| ID | Priority | Story |
|---|---|---|
| US-1 | P0 | As a developer, I want to configure and start one fake logger, so that I can point it at my own listener. |
| US-2 | P0 | As a developer, I want samples pushed on a schedule and on demand, so that I can test ingestion without waiting. |
| US-3 | P0 | As a QA engineer, I want repeatable values that follow a day/night curve, so that I can assert exact results. |
| US-4 | P0 | As a developer, I want a documented, replaceable frame format and a placeholder register map, so that I can decode samples now and change formats later. |
| US-5 | P0 | As a developer, I want the simulator to survive an unreachable or dropped target, so that restarting my service does not mean restarting the simulator. |
| US-6 | P0 | As a QA engineer, I want tests that run on Windows and in CI, so that regressions are caught. |
| US-7 | P1 | As a developer, I want a single send-and-exit run and a clean stop, so that I can script the simulator. |

## Requirements

"Test clock" means a test can set the current time and advance it without real waiting. "Listener" means a TCP server on
localhost started by the test. "(Qn)" means the criterion assumes the recommended default of that open question.

### P0

**US-1 Configure and start**
- **AC-1.1** Given no interval is configured, when the simulator starts, then the interval is 5 minutes.
- **AC-1.2** Given an interval of 1 or 15 minutes, when it starts, then the value is accepted.
- **AC-1.3** Given an interval of 0 or 16 minutes, or a non-number, when it starts, then it exits non-zero, names the
  setting in the error, and sends nothing.
- **AC-1.4** Given a configured host and port with a listener, when a send occurs, then that listener receives the frame.
- **AC-1.5** Given no host is configured, when it starts, then the target host is localhost (assumption A5).
- **AC-1.6** Given no serial number is configured, when a frame is sent, then its serial number begins with `SIM`.
- **AC-1.7** Given a configured serial number that does not begin with `SIM`, when it starts, then it exits non-zero
  and sends nothing (assumption A4).

**US-2 Schedule and send now**
- **AC-2.1** Given a test clock and the default interval, when the simulator starts and 14 minutes pass, then exactly 3
  frames are sent, at minutes 0, 5 and 10 (Q3).
- **AC-2.2** Given a running simulator, when "send now" is triggered between scheduled times, then exactly one extra
  frame is sent, stamped with the current time, without advancing the test clock.
- **AC-2.3** Given a "send now" at minute 2 with a 5-minute interval, when time reaches minute 5, then the scheduled
  send still occurs at minute 5 (Q3).

**US-3 Values**

Each sample contains: AC power (W), daily energy (kWh), total energy (kWh), PV voltage (V), PV current (A), grid
voltage (V), grid frequency (Hz) and temperature (°C). "Day" and "night" use the configured time offset (Q4).

The limits below are **proposed simulator placeholders, not device specifications**. The owner can change them.

| Item | Proposed placeholder |
|---|---|
| Daylight window | 06:00 to 18:00; all other times are night |
| AC power | 0 to 5000 W |
| PV voltage / current (one string) | 0 to 600 V / 0 to 20 A |
| Grid voltage / frequency (Q5) | 207 to 253 V / 49.5 to 50.5 Hz |
| Temperature | -10 to 85 °C |

- **AC-3.1** Given the same seed, configuration and time range, when two separate runs generate samples, then all
  values, timestamps and encoded frame bytes are identical.
- **AC-3.2** Given two different seeds and otherwise equal inputs, when a full day is generated, then at least one value
  differs.
- **AC-3.3** Given a timestamp, when its sample is generated by a scheduled send, a "send now", or a freshly restarted
  simulator, then the values are identical.
- **AC-3.4** Given any seed, when samples are generated every minute for 3 days, then every value is within the table's
  limits.
- **AC-3.5** Given a night timestamp, when a sample is generated, then AC power and PV current are 0.
- **AC-3.6** Given any seed, when a day is generated, then AC power at 12:00 is above 0 and higher than at both 07:00
  and 17:00.
- **AC-3.7** Given any sample, then AC power is not greater than PV voltage x PV current, within rounding.
- **AC-3.8** Given successive samples within one day, then daily energy never decreases.
- **AC-3.9** Given samples on both sides of midnight, then the first sample of the new day has daily energy 0.
- **AC-3.10** Given samples across several days and restarts, then total energy never decreases.
- **AC-3.11** Given two samples on the same day, then the increases in daily and total energy match within rounding, and
  are not greater than 5000 W x the elapsed time, within rounding.

**US-4 Frame format and register map**
- **AC-4.1** Given the default format, when a frame is received, then a test decoder written only from the format
  document recovers the serial number, timestamp, all eight metrics, quality flag and batch content (Q2).
- **AC-4.2** Given two frames sent back to back on one stream, then the decoder separates them correctly, including when
  the bytes arrive in small pieces.
- **AC-4.3** Given a second encoder added by a test, when it is selected, then its frames are sent, with no change to
  value simulation or sending behaviour.
- **AC-4.4** Given an unknown format name, when the simulator starts, then it exits non-zero and sends nothing.
- **AC-4.5** Given the shipped register map config file, then each of the eight metrics has an entry with unit and
  register placeholder, and each entry is marked `⚠ needs verification`.
- **AC-4.6** Given a register map with a missing or duplicate metric entry, when the simulator starts, then it exits
  non-zero, names the metric, and sends nothing.
- **AC-4.7** Given a changed placeholder entry in the config file, when the simulator restarts, then the change takes
  effect without any code change (Q6).

**US-5 Send failures**
- **AC-5.1** Given nothing is listening on the target port, when a send occurs, then the failure is reported with target
  and time, and the process keeps running (Q1).
- **AC-5.2** Given a failed send, when a listener appears before the next scheduled time, then the next frame is
  delivered and the failed sample is not resent (Q1).
- **AC-5.3** Given the listener drops the connection, when it accepts connections again, then a later send succeeds
  without restarting the simulator.

**US-6 Windows and CI**
- **AC-6.1** Given a clean checkout on Windows with documented dependencies, when `python -m pytest -q` runs, then the
  simulator tests pass without elevated rights or hardware.
- **AC-6.2** Given the CI environment (Q7), when the same command runs, then the tests pass.
- **AC-6.3** Given expected values for a fixed seed and time stored with the tests, when they run on Windows and in CI,
  then both produce those values.

### P1

**US-7 Scripting**
- **AC-7.1** Given a listener, when the single-send run is used, then exactly one frame is sent and the exit code is 0
  (Q3).
- **AC-7.2** Given nothing is listening, when the single-send run is used, then the exit code is non-zero (Q1).
- **AC-7.3** Given a running simulator, when the user interrupts it, then it closes its connection and exits without an
  error trace.

### P2

None in this scope. Deferred items are listed under Non-Goals and have no stories or criteria.

## Success metrics

- All P0 acceptance criteria pass on Windows and in CI.
- A developer following the documentation gets a first decoded sample on localhost with one simulator command.
- The simulator test suite finishes in under 60 seconds (proposed target).
- No real serial number, password or credential appears in code, config, tests or documentation.

## Assumptions

- **A1** The 5-minute default and 1-15 range are as stated in the F-002 requirement. Intervals are whole minutes.
- **A2** Push is one way: the simulator does not wait for or act on a reply.
- **A3** Plain TCP without encryption or login is acceptable, because only synthetic data is sent, for development.
- **A4** A `SIM` prefix is enough to mark a serial number as fake (proposed convention).
- **A5** Localhost is a safe default target.
- **A6** One PV string; no season, location or weather modelling.
- **A7** Quality flag is always "good" while faults are deferred.

## Open questions

Recommended defaults are proposals only; none is decided.

### Answer before design (Gate C)

| ID | Who | Question | Recommended default |
|---|---|---|---|
| Q1 | owner | What happens when the target is unreachable or the connection drops? | Report it, drop that sample, keep running, try again at the next send. No buffering or backfill. Single-send exits non-zero. |
| Q2 | owner, engineering | With no ingestion contract yet, what does a frame carry? | F-001's suggested contents: logger id, timestamp, metrics, quality flag, batch (one sample per batch). Treated as provisional. |
| Q3 | owner | What does "send now" mean? Is there a send at startup? | Both a trigger in a running simulator and a single-send-and-exit run. Send at startup. "Send now" does not move the schedule. |
| Q4 | owner | Which time zone defines day, night and the daily reset? | A configurable fixed UTC offset (no daylight saving); timestamps carry it. |

### Can wait

| ID | Who | Question | Recommended default |
|---|---|---|---|
| Q5 | owner | Are the placeholder limits, including 230 V / 50 Hz grid and 5 kW size, right for the target sites? | Keep them until real site data exists. |
| Q6 | engineering | What does the register map control in the simple format? | Metric names, units and scale; register addresses are loaded and checked but not sent. |
| Q7 | engineering | Which CI system and operating systems? A simulator test workflow does not exist yet. | GitHub Actions on Windows and Linux. |
| Q8 | owner, engineering | F-001 T0 described transport as HTTPS and/or MQTT; F-002 says TCP, which governs here. Which will the ingestion contract use? | Decide with G10; keep sending separable from value simulation. |
| Q9 | data | ⚠ needs verification: is the logger label really "Deye DL1000B-WIFI"? | Do not rely on it; keep the simulator brand-neutral. |
| Q10 | data | ⚠ needs verification: what are the inverter brand, model, register map, PV string count and ratings? | Keep placeholders; never guess registers. |
| Q11 | data | ⚠ needs verification: what protocol and push behaviour does the real logger use? | Assume nothing; revisit with the deferred V5 work. |

Legal: no open questions for this core scope.
