# ADR-002: The default frame is one line of JSON

**Status:** Accepted (owner, Gate C, F-002, 2026-12-24)
**Date:** 2026-12-24
**Deciders:** owner; solution-architect

## Context

The simulator needs one simple, documented format that a receiver can decode from the document alone (AC-4.1), and that
separates frames on a TCP stream even when bytes arrive in pieces (AC-4.2). DIGI SIDL has no ingestion contract yet. Early
ingestion code will probably be written against this format, which makes it costly to change later.

## Decision

Use `simple-v1`: one ASCII JSON object per line, ended by `0x0A`. Values are integers with a stated number of decimals, so
`{"raw":2305,"decimals":1}` means 230.5. The full definition is in section 6 of the F-002 `design.md`.

## Options considered

| | A. JSON lines | B. Length prefix + JSON | C. Custom binary with checksum |
|---|---|---|---|
| Complexity | Lowest | Low | High |
| Cost | About 700 bytes per frame | About the same | Under 100 bytes, but more code and documentation |
| Scalability | Fine at one frame per minute or slower | Fine | Best for very large volumes |
| Team familiarity | High | Medium | Low |

- **A.** Pros: readable in any terminal; a decoder is a few lines. Cons: larger; no checksum beyond TCP's own.
- **B.** Pros: allows any payload. Cons: not readable directly; one wrong length loses the rest of the stream.
- **C.** Pros: closest in style to device protocols. Cons: could be mistaken for a real vendor format, which it would not be.

## Trade-off analysis

Frame size does not matter at this send rate, while easy debugging does. Integers with decimals avoid floating-point
differences between languages, at the cost of one extra step for the decoder.

## Consequences

- **Easier:** writing and debugging a listener; adding fields, because decoders ignore unknown ones.
- **Harder:** nothing in the current scope.
- **Revisit later:** when the ingestion contract is agreed (G10). An incompatible change must use a new format name. The
  encoder registry allows both formats to exist together.

## Action items

- [x] Owner approves at Gate C
- [ ] Developer writes the test decoder from section 6 only, without importing simulator code
- [ ] Compare with the ingestion contract once it exists
