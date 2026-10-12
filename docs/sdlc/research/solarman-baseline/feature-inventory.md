# Feature inventory (public-only)

Legend: O = observed on public page, I = inferred, ? = ⚠ needs verification.

## Client (Solarman Smart - site owner)
| Feature | Basis | Evidence |
|---|---|---|
| Add data logger by typing SN or scanning QR/barcode (SN printed on box/body) | O | E4 |
| Entry via Home "+" or Device tab | O | E4 |
| Wrong-SN error if an inverter SN is entered instead of logger SN | O | E5 |
| View plant generation data, device info, alerts | O (member role) | E6 |
| Share plant with installer/personnel with a role (ordinary member = view only; administrator = operate, no delete) | O | E6 |
| Authorise a merchant (installer) to a plant; limit seen: 5 merchants/plant/day | O (snippet) | E6, E8 |
| Wi-Fi logger network configuration, wait ~5-10 min for first data | O (snippet) | E4/E5 |
| Alert viewing and notifications | I | - |
| Charts, energy history, income/CO2 | ? | none public |

## Vendor (Solarman Business - installer/company)
| Feature | Basis | Evidence |
|---|---|---|
| Plants list/monitoring, plant details, device details | O (snippet) | E3 |
| Add logger/gateway to plant by SN (Add > Add New Gateway/Logger) | O | E3 |
| Bulk device import via Excel in "Device Library" | O (snippet) | E8 |
| Alerts menu: types Failure / Warning / Notice; status Open / Closed; windows 1h/12h/24h/7d/30d | O | E2, E8 |
| Alert detail: status, suggested solution, data comparison, actions | O | E2 |
| Fuzzy search alerts by name | O | E2 |
| Alert notification settings: email/SMS to chosen members; frequency/limit | O | E2, E8 |
| Push only after 4 consecutive alerts (plant created on Business) | O (snippet) | E8 |
| Organization: add sub-user; scope = all plants, or authorised + self-created plants | O (snippet) | E8 |
| Custom roles for internal and external members | O (snippet) | E8 |
| Grant plant permission to other merchant/end user (plant creator only) | O | E6 |
| Delete plant (only Business-created plants) | O (snippet) | E8 |
| Multi-brand inverter support (claimed 176+ brands) | O marketing | E8 ⚠ |
| Reports, O&M tickets, firmware/remote control, fleet analytics | ? | none public |

Would not copy: branding, texts, icons, marketing claims.
