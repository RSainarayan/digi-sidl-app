# Gap list: reference vs DIGI SIDL

Diff done in this pass: `docs/sdlc/features/*/requirements.md` - none exist. `docs/sdlc/adr/` - empty (only `.gitkeep`). So DIGI SIDL currently covers none of these; every row is a gap by default. Only CLAUDE.md (scope statement: vendors and clients view inverter data) exists as a baseline.

| # | Reference capability | DIGI SIDL status |
|---|---|---|
| G1 | Add logger by SN/QR into plant | Gap (no requirements) |
| G2 | Alerts Failure/Warning/Notice, Open/Closed, windows, detail+solution | Gap |
| G3 | Notification settings (email/SMS/push, frequency, limit, consecutive threshold) | Gap |
| G4 | Vendor org, sub-users, custom roles, plant-scope | Gap |
| G5 | Plant sharing client<->vendor with role | Gap |
| G6 | Bulk device import | Gap |
| G7 | Logger health status (NET/COM-like) in UI | Gap |
| G8 | Telemetry charts, reports, income | Gap; unknown in reference too |
| G9 | Multi-brand inverter support | Gap; unverified |
| G10 | Ingestion contract + simulator (new, from transport analysis) | Gap; no ADR |
| G11 | Edge poller agent with store-and-forward (new) | Gap; needs ADR on transport; register map unsourced |
| G12 | Configurable polling interval + on-demand read (new) | Gap |

Would not copy: branding, copy, protocols, private APIs, the legacy 3.0 vs Business plant split.
