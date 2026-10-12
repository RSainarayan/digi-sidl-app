# Inferred data model (inferred from help text only; ⚠ needs verification)

Basis: vocabulary in E2-E6. Field lists are NOT observed; only entity names are suggested.

| Entity | Inferred from | Candidate fields (I) |
|---|---|---|
| Organization/Company (vendor) | "Organization", sub-users | name, users |
| User | members, sub-account | role, plant scope (all / authorised + created) |
| Role | custom roles, ordinary member, administrator | permission set |
| Plant | plant creator, delete rule | creator, origin (Business vs legacy 3.0), owner/end user |
| PlantAccess (grant) | authorise merchant/end user | plant, grantee, role, granted_at |
| Logger (gateway) | add by SN | SN (secret-ish, redact), plant, status |
| Device (inverter etc.) | device list/library, comm address 1 | brand, model, logger, address |
| Alert | name, type, status | type Failure/Warning/Notice, status Open/Closed, device, plant, opened/closed time, suggested solution |
| NotificationRule | alert notification settings | recipients, channel email/SMS/push, frequency, limit |
| Measurement | generation data | ⚠ unknown (metrics, intervals) |

Relationships (I): Organization 1-n User; Plant n-n User via PlantAccess; Plant 1-n Logger; Logger 1-n Device; Device 1-n Alert/Measurement.
Unknown: telemetry schema, units, interval, aggregation, tariff/income, tenancy hierarchy depth.
