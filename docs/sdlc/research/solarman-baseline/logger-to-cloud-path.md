# Logger to cloud path (second pass)

## Observed (public pages)
- Stick-type logger plugs into the inverter; Wi-Fi models need router configuration first, data appears ~5-10 min later (E4/E5).
- Inverter communication address should be 1 for connection (E5) ⚠ needs verification per model.
- Logger is registered to a plant by its serial number (typed or QR-scanned); using the inverter SN fails (E4, E5).
- LED meanings from third-party Deye datasheets (E7): NET solid = connected to server; COM solid = inverter link OK; wait 2 min after power-on; reset button 5 s reboot, 10 s factory reset.
- Default upload interval 5 min; Wi-Fi loggers can be set down to a minimum of 1 min via a support ticket (E9, E10, search-result summaries; pages not fully read, ⚠ needs verification). One forum thread (anecdotal) says 300 s default.
- Community protocol docs (E11, pysolarmanv5): Solarman loggers listen on TCP port 8899 by default; Modbus RTU frames are wrapped in a "V5" frame that includes the 4-byte logger serial number; local use does not disrupt the Solarman cloud. The page says nothing on firmware versions or upload intervals. ⚠ unverified for this firmware; community source, not the vendor.

## Owner's logger (photos in `docs/images/`, 5 images, observed)
- Form factor: black cylinder, USB stick-type; USB-A male plug on a flat mounting plate with two screw slots (image 3, 4, 5).
- Label (rating sticker): "Deye Data Logger", model printed as DL1000B-WIFI, DC 5 V 1.5 W, FCC/CE marks (image 4). Model is a visible label field; ⚠ needs verification against Deye datasheet.
- Identity label: fields present are title "Data Logger", a QR code, an SN field and a PWD field (image 5). Values are `[redacted]`. QR content not decoded or recorded.
- LEDs: two, named NET and COM (image 5). No READY/SER label seen.
- Other: a round button on the end cap (images 1, 2), likely the reset button (⚠ needs verification).
- Connector: USB-A; Wi-Fi uplink (per model name, ⚠ needs verification).

## Transport options for MVP (comparison)
| Option | How | Effort | Risk | Speed to first data |
|---|---|---|---|---|
| T0 Simulator-first | A simulator service emits synthetic samples to DIGI SIDL's own ingestion contract (HTTPS and/or MQTT) | Low (days) | Very low; no hardware, no legal exposure | Fastest; unblocks UI, alerts, rollups |
| T1 Edge poller on same LAN | Small agent on a Pi/PC on the site LAN polls the stick on port 8899 (V5/Modbus TCP, E11) at a configured interval, buffers locally, pushes to DIGI SIDL over HTTPS or MQTT | Medium (1-3 weeks): V5 framing via library, register map still needed | Medium: register map unsourced (⚠ needs verification); stick may allow only one local client; firmware differences; agent deployment per site; no changes to the stick | Fast once one site has the agent |
| T2 Repoint the stick's server | Reconfigure the stick to send to a DIGI SIDL endpoint | Medium-high: needs a server that speaks the stick's cloud protocol (unsourced) | High: voids/breaks Solarman monitoring, possible warranty and terms issues, protocol unverified, ⚠ legal unknown | Slow, uncertain |
| T3 Solarman cloud API | Pull from Solarman's official/open API | Low-medium if an official API is available to the owner (⚠ needs verification: availability, terms, rate limits) | Medium: dependency on a competitor, terms (⚠ legal unknown), rate limits, data cadence not ours | Fast if access is granted, but not DIGI SIDL-owned data path |

## Recommendation (for owner decision; not decided here)
1. Start with T0 simulator now: define DIGI SIDL's own ingestion contract (logger/device id, timestamp, metric set, quality flag, batch) so any later transport plugs in.
2. First real transport: T1 edge poller, one site, fixed configurable interval, store-and-forward buffer, outbound-only HTTPS (MQTT later if scale needs it). It leaves the stick and Solarman cloud untouched, so it is the least invasive and quickest real path.
3. Defer T2 (invasive, unsourced). Treat T3 only as an optional comparison source if the owner already has sanctioned access.
4. Blocking unknown for T1: the register map for the connected inverter; get it from the inverter vendor's public documentation, cite it, then verify against a real read. Do not guess registers.

## Cadence
Fixed configurable interval polling plus an on-demand near-real-time read; see non-functional-needs.md (A2, A10).

## Not copied
Solarman cloud protocol, branding, private APIs. DIGI SIDL defines its own contract.
