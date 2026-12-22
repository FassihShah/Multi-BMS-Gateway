# Equipment and compatibility matrix

Project: Smart Logics Multi-BMS Communication Gateway  
Owner: Protocol lead (proposed, not yet named) · Status: Open, TASK-005 · Updated: 2026-12-22

**No battery or inverter pairing has been tested. No manufacturer message is verified.** Message-level evidence lives in the [protocol evidence register](protocol-evidence-register.md).

## How to read the evidence

| Basis | Meaning |
| --- | --- |
| Documented | A named document or unit label, with its revision, has been reviewed. |
| Stakeholder statement | Someone said it. It is not confirmed by a label or manufacturer document. |
| Unknown | Nothing is recorded. The value must not be assumed. |

## Target equipment

Nothing below is documented yet.

| Item | What we have | Basis | Still unknown | Owner | Status | Next evidence |
| --- | --- | --- | --- | --- | --- | --- |
| Battery | Pylontech US5000, 48 V, 4.8 kWh, LiFePO4, as a development reference | Stakeholder statement ([PRD](PRD.md)) | Exact test unit, hardware revision, firmware, region | Integration engineer | Open | Photo of the unit label; firmware reading; user manual and its revision |
| Primary inverter | Solis S6 low-voltage hybrid; reference family S6-EH1P(3–10)K-L-PLUS | Stakeholder statement | Exact SKU, firmware, region, supported battery profile setting | Integration engineer | Open | Photo of the rating label; firmware screen; installation manual and its revision |
| Secondary inverter | Solis S7 low-voltage hybrid; reference family S7-EH1P(3–6)K02-NV-YD-L | Stakeholder statement | Same as S6, assessed separately | Protocol lead | Open | Same items for the S7 unit |
| Access to a battery and an inverter | Said to be available; the units are not recorded | Stakeholder statement | Which units, where, and on what terms | Project owner | Open | Written list of units and who may use them |
| S6 and S7 protocol | A consultant said both use the same protocol | Stakeholder statement | Whether messages, startup and firmware behaviour match | Protocol lead | Unverified | Separate manufacturer evidence for each |

## Rights, approvals and reviewers

| Input | Status | Owner | Next evidence | Blocks |
| --- | --- | --- | --- | --- |
| Manufacturer protocol documentation and permission to use it | Not requested | Project owner | Written request to Pylontech and Solis or their distributor | TASK-008, TASK-012 |
| Permission to capture and keep traces | Not obtained | Project owner | Written terms covering capture, storage and sharing | TASK-007 real case, TASK-017 |
| Regional compatibility list and warranty effect | Not checked | Integration engineer | Dated manufacturer list for the region; warranty statement | Physical use |
| Qualified electrical reviewer | Not named | Project owner | Name and scope of review | TASK-014, any physical connection |
| Authorized bench operator | Not named | Project owner | Name and approved procedure | TASK-014 |
| Technical lead and protocol lead | Not named | Project owner | Names | Reviews and sign-off |

## Compatibility claims

One row per exact battery, inverter, firmware, region and mode. Statuses: unverified, simulation-only, read-only verified, supervised test passed, blocked, not supported.

| Battery | Inverter | Mode | Status | Fields covered | Date | Reviewer | Blocker |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Synthetic A v1 and B v1 | Synthetic inverter v1 | Simulation | Simulation-only | Voltage, SoC, permissions, current limits, faults | 2026-12-22 | Pending | Says nothing about real equipment |
| Pylontech (exact unit unknown) | Solis S6 (exact unit unknown) | Any physical mode | Unverified | None | — | — | Unit identity, documentation, baseline trace, electrical approval |
| Pylontech (exact unit unknown) | Solis S7 (exact unit unknown) | Any physical mode | Unverified | None | 2026-12-22 | Pending | Not in any model list of the Solis battery list read; no manual reviewed. [Assessment](s7-assessment.md) |

## Candidate sources, not yet reviewed

These links came with the project brief. Nobody has reviewed them as evidence, and a general support page does not verify a message.

- [Solis third-party battery compatibility guidance](https://solis-service.solisinverters.com/en/support/solutions/articles/44002816058-battery-compatibility-with-solis)
- [Solis battery communication ports guide](https://solis-service.solisinverters.com/en/support/solutions/articles/44002484785-communication-ports-for-battery-connection)
- [Solis battery compatibility list guidance](https://solis-service.solisinverters.com/en/support/solutions/articles/44002547213-solis-battery-compatibility-list)
- [Pylontech](https://en.pylontech.com.cn/)

## A lead for S6, not yet reviewed

The [Solis battery matching list](https://www.solisinverters.com/uploads/file/Solis-Battery-Matching-GLOBAL-Pamphlet.pdf) GLOBAL-V3.9, read on 2026-12-22 for the [S7 assessment](s7-assessment.md), names S6-EH1P(3-10)K-L-PLUS among its low-voltage models and lists "US5000 (CEI 0-21)" with battery option `PYLON_LV` in that section. CEI 0-21 is an Italian grid standard, so the entry may not cover other variants or markets. It does not change any status above.

## What to collect first

1. Label photos of the battery and each inverter. Remove or cover serial numbers before adding anything to this repository, which is public.
2. Firmware versions as shown by each unit.
3. The country or region of installation.
4. Manual titles and revision numbers. Keep the files outside the repository.
5. Which gateway and bench items are already owned or can be borrowed ([hardware list](hardware-bom.md)).

Reading a label or a settings screen is enough for items 1 and 2. Do not connect or rewire anything to collect them.
