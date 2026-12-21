# Smart Logics gateway diagnostic dashboard design

Project: Smart Logics Multi-BMS Communication Gateway  
Complexity: Advanced  
Status: Approved  
Version: 0.1  
Owner: Smart Logics technical lead (proposed design reviewer)  
Last updated: 2026-12-21  
Based on: [Approved PRD v0.1](PRD.md), [approved architecture](architecture.md), [approved operations companion](operations.md), and [F06 engineering diagnostics](specs/F06-engineering-diagnostics.md).

## What the engineer needs to see

An engineer opening the dashboard during a test should be able to identify the operating mode, the battery being observed, the age and quality of a critical field, and the gateway’s reported output decision. A reviewer needs to follow that decision to the corresponding run, revision and time. The dashboard reads the local API. M0 delivers that API first. These screens belong to the full V1.

**One case governs the visual hierarchy.** Battery A keeps reporting voltage after its charge permission expires. A moment later the browser loses contact with the API. Both observations matter, but only the first tells the engineer what the gateway decided. The wireframe illustrates both views with synthetic data.

| Battery A · Simulation | Permission expired, API reachable | After the next poll fails |
| --- | --- | --- |
| Connection | Connected · snapshot received 14:02:10 UTC | API unavailable · last contact 14:02:10 UTC |
| Charge decision | Withheld · charge permission expired | Last reported: Withheld · current decision unknown |
| Pack voltage | 51.2 V · Valid | Last reported: 51.2 V · valid at last snapshot |
| Native charge permission | Stale · last valid value was Allowed | Stale at last snapshot · last valid value was Allowed |
| Output destination | Synthetic peer only | Last reported destination: Synthetic peer only |

The numbers and times above are illustrative. The UI does not derive a charge decision from voltage, calculate profile deadlines, or infer inverter receipt from transport submission.

## Screens and navigation

Use a persistent header for Smart Logics, mode, API contact and last successful snapshot time. Below it, use **Overview**, **Batteries**, **Inverter** and **Events** as stable navigation links. A direct link opens the same view as in-app navigation. Put the page title first in the content area. Keep mode and freshness visible on narrow screens.

| Screen | Layout, reading order and actions | Data and requirement |
| --- | --- | --- |
| Overview | Lead with mode and reported output destination/policy. Show decision and reason, then separate process health, battery link and inverter link. List batteries with device identity, communication health and a text link to details. Follow with a distinct aggregate section showing membership and assumptions. A physical single-device selection names that device. | Gateway, health, batteries, aggregate and inverter snapshots. FR-DIAG-001, FR-STATE-002, FR-SAFE-001. |
| Batteries | Stable list ordered by configured identity. Each row shows device, profile, source mode, health, last receipt and a link. Preserve row order and keyboard focus across polls. | Battery list. FR-STATE-001, FR-DIAG-001. |
| Battery detail | Lead with device ID, profile and source. Show charge and discharge separately, each with native permission, limit, quality and reported decision/reason where the API associates it with that device. Follow with field/value/unit/quality/age rows, native faults and receipt details. Link to events for this run/device using sanitized event metadata. | Device detail and related gateway evidence. If only an aggregate decision exists, label it on Overview. FR-BAT-002, FR-STATE-001, FR-SAFE-001. |
| Inverter | Show mode, peer or target, exact profile status, input-link health, reported decision and observed submission status. Show last received message metadata and time when available. Distinguish “Submitted to transport” from a verified peer response. Unverified S7 has its own status. | Inverter and gateway snapshots. FR-INV-001, FR-INV-002, FR-SAFE-002. |
| Events and export | Show UTC time, severity, source, event reason and run/revision. Preserve the current page while reading. Use explicit paging and “Show latest” to start a new range. An export panel accepts a bounded UTC interval and explicit credential. | Paginated events and protected export. FR-DIAG-002, NFR-AUD-001, NFR-SEC-001. |

**Modes and roles.** Use the exact labels **Simulation**, **Replay**, **Live monitoring** and **Supervised live**. Show the operating mode separately from safety readiness and output authority. Simulation identifies the synthetic peer, replay the test sink, and live monitoring the disabled physical output. Supervised live displays only the authority reported by the gateway. All readers get the same read-only navigation. Export permission applies only to event downloads. Commissioning is outside the dashboard.

## Data and component behavior

| Reusable element | Content and behavior |
| --- | --- |
| Mode and connection strip | Label mode in text. Show API contact separately from device/transport health. On initial connection failure show “Gateway unavailable — no snapshot received” and a Retry button. After a later failure keep the prior snapshot with a prominent “Last reported” label and UTC contact time. Retry performs a read. |
| Decision panel | Show reported state, direction, reason and affected source or aggregate. Distinguish native permission, evaluated decision and observed transport result. A native prohibition reads “Denied by battery.” A missing permission reads “Unknown.” A stale last-good value belongs in secondary text. |
| Field row | Display units next to numeric values and align numeric values with tabular figures. Use profile precision as reported. Keep a true zero visible. Display field quality as Valid, Stale, Missing, Invalid or Unsupported. An invalid sample can show a separately labeled last-good value and time. No numeric placeholder for an unknown. |
| Fault and event row | Pair severity with text. An explicitly empty active list reads “No active faults reported.” Unavailable fault evidence reads “Fault information unavailable.” Event details carry the source, run, revision and UTC timestamp. Restricted raw payloads do not appear in the view. |
| Status notice and action | Reserve inline notices for the affected section, such as “Event history unavailable.” A page-wide API failure goes above the last snapshot. Use buttons for retry, paging and export and links for navigation. Announce an outcome once per transition. |

**Polling and coherence.** A loading view shows the heading, requested resource and “Waiting for first snapshot.” On success, use the response’s run and revision. Prevent a late response from overwriting a newer one. Show age between polls based on elapsed time since the last received snapshot, with replay timing labeled separately. For a paused replay, report field age at the replay position and elapsed browser contact age separately. Field quality and decisions come from the gateway. Handle a new run by clearing prior values before showing the new run. When related endpoints refer to different revisions, show their individual timestamps and withhold any combined interpretation until they agree.

**Partial failure.** A device disconnect reported by a reachable gateway is a device-level condition. An API connection loss makes current gateway state unknown. If only one endpoint fails, label that section and preserve independently confirmed sections. On reconnect, replace historical labels only for successfully refreshed data. A removed device detail shows “Battery unavailable” with a link back to Batteries. An empty registry, an empty event range and inaccessible event storage each get distinct text.

## Visual system and responsive layout

Use an English-language engineering interface. The brand name is **Smart Logics**. Use a text wordmark. Keep values, units, evidence and actions prominent. Ship fonts locally or fall back to the OS stack so the dashboard works offline.

| Token | Proposed value and use |
| --- | --- |
| Surfaces and text | Page #F4F7F8, panel #FFFFFF, primary text #172B36, secondary text #435862. Use #667A83 for interactive boundaries. |
| Semantic colors | Link/focus #075A80, verified/valid #146143, stale/degraded #805200, fault/denied #9F2832. Use semantic text on a white panel and pair it with a visible word. A mode badge is informational. |
| Typography | System sans-serif. Page title 28/36 px, section title 20/28, body 16/24, metadata 14/20. Use system monospace for IDs and tabular numerals for measurements and times. |
| Layout | Content width up to 1280 px. Space scale 4, 8, 12, 16, 24 and 32 px. Panel radius 8 px. Use 1 px boundaries and 2 px offset focus outlines. Minimum action area 44 × 44 CSS px. |
| Responsive | At 1024 px and wider use paired summary panels above full-width detail. At 600–1023 px wrap navigation and stack measurement groups as needed. Below 600 px use a single column, labeled field/value rows and vertically stacked event records. Keep mode, identity, unit, quality and age visible. |

Use semantic headings, a skip link, landmark navigation, labeled table headers and real buttons/links. Each screen has one primary heading. Tab order follows reading order. On navigation focus the new heading; when returning to the list restore focus to the device link when present. On hover underline links. On keyboard focus show a high-contrast outline. Disabled actions have a nearby reason. Errors are linked to their fields. Use a polite live region for contact, authorization and export outcomes, never for every telemetry tick. Respect reduced motion and preserve content at 200% zoom and 320 CSS px. Use explicit UTC and units throughout, with full timestamps available beside relative ages.

## Export interaction and validation

1. From Events, open **Export events**. Show the UTC start and end, the permitted range or limits when supplied, and which redacted fields are included. Label the credential field “Export credential,” mask its value and keep it in memory only. Never put it in a URL or persist it.
2. Require a valid interval with the start earlier than the end and a credential for the protected request. On validation failure retain nonsecret inputs, show the field error and focus the first invalid field. Clear credentials on close or completion. The server enforces authorization and all limits.
3. During download disable repeat submission. A completed response offers the authorized file and reports the included interval. For a 401 ask for a valid credential, for a 403 show “Export access denied,” and for a limit error explain which bound to reduce. A 429 observes the server retry guidance. A 503 reports event storage unavailable. Avoid showing partial downloads as successful. No physical action or destructive confirmation is available.
4. An expired event cursor offers **Restart event list**. A bounded, empty range reads “No events in this range.” Ordinary readers can continue inspecting snapshots after an export denial.

## Design review and QA

| Walkthrough | Evidence to collect during implementation | Acceptance reference |
| --- | --- | --- |
| Two simulated batteries, one expired permission | Trace from Overview to the correct battery and reason; check separate charge/discharge, zero, false, unknown, stale and unavailable faults. Repeat after API loss, recovery, a late response and a new run. | AT-DIAG-001-01, AT-STATE-001-01, AT-STATE-001-02 |
| Read-only access in each mode | Verify visible provenance and actual destination on every screen. Keyboard and direct links expose no mode, limit, authorization or transmit controls. Verify server denial independently. | AT-DIAG-001-02, AT-SAFE-002-01 |
| Event evidence and export | Exercise allowed, denied, over-limit, empty, expired-cursor and storage-unavailable cases. Inspect redaction, displayed source, UTC time and run/revision. | AT-DIAG-002-01, AT-AUD-001-01 |
| Accessibility and layout | Test keyboard-only, screen reader, color removed, reduced motion, 200% zoom and 320/768/1280 px viewports. Verify focus after polls, no clipped IDs/units, 4.5:1 ordinary text contrast and 3:1 interface/focus contrast. | AT-UX-001-01 |

**Design approval.** On 2026-12-21 the Smart Logics project owner approved design v0.1 and authorized the engineering rules stage. The configured polling interval, export bounds and credential provisioning come from deployment policy. Design approval covers how the UI presents those rules. The walkthroughs above remain unexecuted until an implementation exists.
