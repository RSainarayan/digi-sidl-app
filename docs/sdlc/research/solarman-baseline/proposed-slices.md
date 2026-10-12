# Proposed slices (for requirements-analyst; provisional, public-only basis)

| Slice | Role | One-line goal |
|---|---|---|
| S1 Tenancy and roles | vendor | Vendor org with sub-users and role-based plant scope. |
| S2 Plant and logger registration | vendor, client | Create plant and attach a logger by SN or QR with clear errors. |
| S3 Logger health | vendor, client | Show logger online/inverter-link status and troubleshooting hints. |
| S4 Telemetry ingest and rollups | system | Ingest samples and serve current plus historical generation. |
| S5 Plant dashboard | client | Owner sees generation and device status for own plants. |
| S6 Fleet dashboard | vendor | Vendor sees all authorised plants and their status. |
| S7 Alerts | vendor, client | Alert list with type, Open/Closed, time windows, detail. |
| S8 Alert notifications | vendor | Configure recipients, channels, frequency, consecutive threshold. |
| S9 Plant sharing | vendor, client | Grant a role on a plant to another user or merchant. |
| S10 Bulk import | vendor | Import devices from a spreadsheet. |

Dependencies: S1 -> S2 -> S4 -> S5/S6/S7 -> S8. Charts/reports deferred until the owner shows the reference screens.
