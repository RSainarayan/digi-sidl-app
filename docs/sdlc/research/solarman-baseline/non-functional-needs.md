# Non-functional needs (second pass)

Solarman's real scale/latency is not public in pages read. Everything in the table is an ASSUMPTION for owner confirmation, not an observation. Observed items are labelled.

## Observed (public, via help-center summaries; ⚠ needs verification, pages not fully read)
- Default upload interval 5 min; Wi-Fi loggers adjustable down to 1 min via support ticket (E9, E10). Platform buckets data to 5-min intervals; apps default to manual refresh (E9).
- Alerts push after 4 consecutive occurrences (E8).

## Assumptions
| Area | Assumption (A) | Note |
|---|---|---|
| Scale | A1: 10k plants, 50k loggers at launch; headroom 10x | owner to set |
| Ingest | A2 (revised): fixed configurable polling interval per logger, default 5 min, range 1-15 min. At 50k loggers: 5 min is ~167 samples/s (~14.4M/day); 1 min is ~833/s; plan for 10x burst | Interval is DIGI SIDL's choice; 5 min matches Solarman's cited default only as a reference |
| Latency | A3: dashboard data <= interval + 2 min stale; page load p95 < 2 s; alert raised < 5 min | |
| Retention | A4: raw 13 months, hourly/daily rollups multi-year | |
| Multi-tenancy | A5: tenant = vendor org; clients linked via plant access; row-level isolation, tested | observed: scope by authorised plants (E8) |
| Alerts | A6: dedupe + threshold before push (consecutive-count rule like E8) | |
| Security | A7: device credentials in env/secret store, per-logger identity; device passwords never stored in repo or docs | CLAUDE.md |
| Cost | A8: store rollups, tier raw data; budget ceiling TBD | |
| Availability | A9: 99.5%; edge agent buffers locally so cloud outages do not lose samples | |
| On-demand read | A10 (new): user can trigger an on-demand near-real-time read (target <= 30 s end to end, rate-limited per plant) besides scheduled polling | |
| Poll vs push | A11 (new): MVP = polling at the edge, then batched push to cloud; continuous streaming not assumed | owner asked continuous vs interval; recommendation is interval |

Not copied: Solarman's numbers (e.g., 5 merchants/day limit) are context only.
