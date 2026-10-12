# solarman-baseline - public-only, second pass

Status: done for this scope (public sources + owner's logger photos; no login, no browser session).

## legal unknown
⚠ legal unknown: whether studying or imitating Solarman Smart / Solarman Business is allowed under their terms of service and IP rights is NOT answered here. The owner replied "yes" and chose to proceed; that is a decision to proceed, not a legal review. The flag stays open until someone qualified reviews the terms.

## Index
- feature-inventory.md, screen-flow-map.md, data-model-inferred.md, observed-api-shape.md (empty by owner decision)
- logger-to-cloud-path.md (transport comparison + recommendation), non-functional-needs.md (A1-A11), gap-list.md, proposed-slices.md

## Evidence
- E1 Login pages (pro./home.solarmanpv.com): empty fetch; nothing learned.
- E2 Help center "Alerts": https://helpcenter.solarmanpv.com/portal/en/kb/articles/alerts-10-10-2025
- E3 "Add Logger (Business)": https://helpcenter.solarmanpv.com/portal/en/kb/articles/add-logger-solarman-business-web
- E4 "Add a Logger (Smart APP)": https://helpcenter.solarmanpv.com/portal/en/kb/articles/add-a-logger
- E5 "device cannot be added" article: https://helpcenter.solarmanpv.com/portal/en/kb/articles/adding-a-data-logger-shows-this-device-cannot-be-added-to-the-plant-please-confirm-that-the-device-serial-number-is-correct-22-10-2025
- E6 Plant authorisation: https://helpcenter.solarmanpv.com/portal/en/kb/articles/how-do-i-authorise-a-plant-to-another-merchant and https://helpcenter.solarmanpv.com/portal/en/kb/articles/how-to-authorize-plants-for-end-user
- E7 Deye stick-logger datasheet (third party): https://www.deyeinverter.com/deyeinverter/2025/06/24/[b]datasheet_lsw-5en_250624_en.pdf
- E8 Search-result snippets only (alerts consecutive rule, scope).
- E9 Help center, upload interval (search summary, not fully read): https://helpcenter.solarmanpv.com/portal/en/kb/articles/in-the-plant-power-data-is-uploaded-once-every-5-minutes-which-specific-value-is-being-uploaded
- E10 Help center, frequency increase (search summary): https://helpcenter.solarmanpv.com/portal/en/kb/articles/can-the-data-upload-frequency-be-increased
- E11 pysolarmanv5 protocol doc (community, not vendor): https://pysolarmanv5.readthedocs.io/en/stable/solarmanv5_protocol.html ⚠ unverified for this firmware
- E12 Owner's logger photos in `docs/images/` (5 JPEGs): used for form factor, label field names, LED names, connector only. SN, password and QR content are `[redacted]` and appear nowhere in outputs.

"Observed" = stated on a public page or photo; "inferred" = reasoning; the rest `⚠ needs verification`.
