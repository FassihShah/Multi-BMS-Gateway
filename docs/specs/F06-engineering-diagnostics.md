# F06 · Read-only diagnostics and export

Project: Smart Logics Multi-BMS Communication Gateway  
Complexity: Advanced  
Status: Approved  
Version: 0.1  
Owner: Smart Logics project owner (scope), technical lead (engineering review)  
Last updated: 2026-12-17  
Based on: [V1 PRD v0.1](../PRD.md) and [project brief](../../CLAUDE.md).

## User flow and scope

During a test, an engineer opens the local dashboard, identifies the mode, chooses a battery and checks the age of a limit. They inspect faults and interface health, then request an authorized, bounded event export for the reviewer. The M0 interface exposes gateway and battery snapshots through the local API. The full dashboard follows in V1.

Diagnostics consumes coherent copies of registry, safety and communication state. The API supplies health, gateway, batteries, per-device detail, aggregate, inverter and paginated events. It supports approved export. The UI identifies simulation, replay, stale fields, unavailable values and loss of contact with the API. Neither reader nor export access can alter mode, limits, hardware settings or transmission authority.

Event records identify source, mode, severity, reason and time. Reads and export use bounded resources independently of the communication loop. Access begins locally; LAN access requires explicit authorization and restrictions. The approved export policy governs evidence visibility.

## Requirements

| Requirement | Required behavior |
| --- | --- |
| FR-DIAG-001 | Show per-device and aggregate state, field quality, mode, faults, interface health and inverter policy through local read-only diagnostics. Show loss of freshness when polling fails. |
| FR-DIAG-002 | Provide bounded event retention, pagination and authorized export without exposing secrets or proprietary raw captures by default. |

## Acceptance cases

All cases are proposed and unexecuted. Each row links the requirement, criterion and test explicitly. Priority is required within the mode and evidence conditions given in the PRD.

| Requirement | Criterion | Observable outcome | Test | Given and when | Expected evidence | Type and execution |
| --- | --- | --- | --- | --- | --- | --- |
| FR-DIAG-001 | AC-DIAG-001-01 | Users can distinguish normal, stale, unavailable and disconnected data. | AT-DIAG-001-01 | Use a mixed-quality scenario, inspect the API and dashboard, then stop API responses while the last snapshot remains on screen. | Fields retain units and provenance. The UI uses explicit text for simulation and degraded states and never silently presents old values as current. | E2E · automated API checks plus UI walkthrough |
| FR-DIAG-001 | AC-DIAG-001-02 | Readers cannot control hardware through diagnostics. | AT-DIAG-001-02 | Attempt to write limits, enable live mode or grant transmission through the diagnostic interface while polling. | No request changes runtime authority. Communication decisions proceed independently of failed reads. | Security/integration · automate |
| FR-DIAG-002 | AC-DIAG-002-01 | Only authorized bounded events are exported. | AT-DIAG-002-01 | Populate more than the configured retention and page limits. Request an export with and without authorization, including events with restricted metadata. | Ordinary reads paginate. Unauthorized export is denied. Authorized export respects limits, redaction and retention. | Integration · automate access and boundary cases |

