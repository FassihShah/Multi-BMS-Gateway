# Solis S7 assessment

Project: Smart Logics Multi-BMS Communication Gateway  
Owner: Protocol lead (proposed, not yet named) · Ticket: TASK-015 · Updated: 2026-12-22 · Review: pending

## Disposition

**Unverified.** No S7 claim is supported for simulation, replay, observation or supervised testing. The reference family is S7-EH1P(3–6)K02-NV-YD-L; the exact unit, firmware and region are still unknown. No S7 test has been run, and nothing learned about S6 applies to this row.

## What was reviewed

Public pages and documents, looked at on 2026-12-22. They were collected and read with an AI assistant; no person has reviewed them yet. The files are not copied into this repository.

| Source | What it says that matters here | Weight |
| --- | --- | --- |
| Solis product pages for this family, [South Africa](https://www.solisinverters.com/za/energy_storage_inverters71/S7-EH1P(3-6)K02-NV-YD-L_za.html) and [Malaysia](https://www.solisinverters.com/my/energy_storage_inverters71/S7-EH1P(3-6)K02-NV-YD-L_my.html) | Low battery voltage, 40–60 V. Works with a range of third-party lithium-ion and lead-acid batteries. No battery communication detail. Read through an automated page summary. | Documented, general |
| [Solis battery matching list](https://www.solisinverters.com/uploads/file/Solis-Battery-Matching-GLOBAL-Pamphlet.pdf), GLOBAL-V3.9 (SHA-256 `14acad5e…9291a`) | **No S7 model appears in any of its model lists.** It says compatibility differs by market and that a non-compatible battery voids the inverter warranty. | Documented gap |
| Older Solis "Compatible Battery List", dated 2021 (SHA-256 `48922328…595be`) | Covers RHI and RAI models only. | Not applicable |
| [Solis US support article](https://usservice.solisinverters.com/support/solutions/articles/73000669626-compatible-batteries-other-batteries-low-voltage-hybrid-only-) | CAN-only closed-loop rules, written for an S6 US model. | Not applicable to S7 |

The battery list address is the one linked from the South Africa product page. The fingerprint identifies the copy that was read.

## Coverage against the S7's own requirements

| Area | Status |
| --- | --- |
| Battery voltage range | 40–60 V, from the product page only |
| Listed compatible batteries, including Pylontech US5000 | Not found |
| Battery port: CAN or RS-485, pinout, bit rate, termination | Not reviewed |
| Protocol, message set and battery option to select | Unknown |
| Startup, heartbeat and timing | Unknown |
| Behaviour when battery communication is lost | Unknown |
| Firmware and region differences | Unknown |
| Observed baseline or trace | None |

## Not reviewed

Solis publishes further documents for the S7 family that could not be read as text, so nothing above relies on them: four files under `solisinverters.com/dataFile/` and two product flyers. A person should open the S7 installation manual and datasheet and record what they say.

## To move this row

1. Label photo and firmware screen of the actual S7 unit, with the serial number covered, and the country of installation.
2. The S7 installation manual for that unit, with its revision.
3. Written confirmation from Solis, for that market, on whether the battery is supported and which option to select.
4. Permission to capture, then an observed baseline of a supported pairing.

Even with all of these, a claim covers only what was checked, and physical work still needs the electrical approval described in the [rules](rules.md).

## AT-INV-002-02

Partly run. With no S6 result and no exact S7 evidence, S7 stays unverified in the [compatibility matrix](compatibility-matrix.md). The second half of the case, a review of S7 manuals, is open.
