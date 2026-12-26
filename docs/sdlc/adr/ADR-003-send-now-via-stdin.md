# ADR-003: "Send now" is a line on standard input

**Status:** Accepted (owner, Gate C, F-002, 2026-12-24)
**Date:** 2026-12-24
**Deciders:** owner; solution-architect

## Context

A running simulator must send an extra frame on request (AC-2.2), on Windows and Linux, and in automated tests. Developers'
scripts may come to depend on whichever trigger is chosen.

## Decision

Any line on standard input triggers one send, so a person presses Enter and a test writes `b"\n"` to the process. A
background thread reads the input and passes the request to the main loop, which does all sending. When the input ends or
is absent, the simulator carries on with its schedule. From another terminal, use the `--once` run: the values for a given
second are the same either way.

## Options considered

| | A. Standard input | B. Local control port | C. Operating system signal |
|---|---|---|---|
| Complexity | Low; one thread | Medium; a second protocol | Low |
| Cost | None | An open port to secure and document | Separate Windows solution |
| Scalability | One terminal per simulator | Can be driven remotely | One process at a time |
| Team familiarity | High | Medium | Low on Windows |

- **A.** Pros: same on both systems; easy to test; opens no port. Cons: needs access to the process's input.
- **B.** Pros: works from anywhere. Cons: adds a listening service to a tool that otherwise only connects outwards.
- **C.** Pros: standard on Linux. Cons: `SIGUSR1` does not exist on Windows.

## Trade-off analysis

One developer running one simulator in a terminal is the use case, and standard input covers it without a security surface.

## Consequences

- **Easier:** testing, and use without learning a command.
- **Harder:** triggering a simulator that runs in the background with no input attached.
- **Revisit later:** if several loggers or remote control are needed, add a control port that calls the same trigger.
- **Platform risk:** Ctrl+C while the thread is waiting for input must exit cleanly. The design uses unbuffered reads and
  short waits for this. `⚠ needs verification` by hand in a Windows console.

## Action items

- [x] Owner approves at Gate C
- [ ] Developer tests the trigger through a subprocess on both systems
- [ ] QA checks Enter and Ctrl+C by hand on Windows
