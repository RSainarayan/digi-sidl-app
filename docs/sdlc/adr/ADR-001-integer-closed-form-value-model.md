# ADR-001: Simulated values are an integer formula of seed, configuration and time

**Status:** Accepted (owner, Gate C, F-002, 2026-12-24)
**Date:** 2026-12-24
**Deciders:** owner; solution-architect

## Context

A sample must depend only on its seed, configuration and timestamp (AC-3.3) and be identical on Windows and Linux (AC-3.1,
AC-6.3). Total energy must also never decrease across restarts (AC-3.10), and must rise in step with power (AC-3.11). A
running counter would satisfy the last two, but would make a sample depend on what was generated before it.

## Decision

Calculate everything with Python integers. Power follows a parabola between 06:00 and 18:00, and daily energy is that curve's
exact integral. Total energy is the sum of whole days since a configured `commissioning_date`, plus today's energy. Seeded
variation comes from SHA-256, not from Python's `random` or `hash()`.

## Options considered

| | A. Integer formula | B. Floating-point sine, rounded | C. Running counter in a state file |
|---|---|---|---|
| Complexity | Low; one polynomial | Low | Medium; file handling and recovery |
| Cost | None | Risk of rare platform mismatches | Every test must manage state |
| Scalability | Sums days once, then cached | Same | One file per logger |
| Team familiarity | Medium; integer scaling needs care | High | High |

- **A.** Pros: identical everywhere by construction; no stored state. Cons: the curve must have an exact integral.
- **B.** Pros: familiar curve. Cons: `sin` comes from the platform's maths library, so the last digit may differ, and
  rounding hides this only most of the time.
- **C.** Pros: works like a real meter. Cons: breaks AC-3.3, because a lost or edited file changes the values.

## Trade-off analysis

The requirements ask for repeatability, not physical accuracy. A parabola looks close enough to a clear day for testing
ingestion, and removes a whole class of failures that appear on only one platform.

## Consequences

- **Easier:** exact test assertions, restarts, and generating any past or future sample directly.
- **Harder:** adding clouds or other irregular curves, since their energy must still be an exact sum.
- **Revisit later:** when real site data or weather modelling is wanted. Any change to the formula changes the stored
  expected values and any recorded test data. Changing `commissioning_date`, seed or offset changes the total as well.

## Action items

- [x] Owner approves at Gate C
- [ ] iot-data-engineer reviews constants and ranges (`⚠ needs verification`: none come from a device)
- [ ] Developer stores expected values and confirms them on Windows and Linux
