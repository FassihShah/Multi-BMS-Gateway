# F02 · Verified Pylontech acquisition

Project: Smart Logics Multi-BMS Communication Gateway  
Complexity: Advanced  
Status: In review  
Version: 0.2  
Owner: Smart Logics project owner (scope), technical lead (engineering review)  
Last updated: 2026-12-22  
Based on: [V1 PRD v0.1](../PRD.md) and [project brief](../../CLAUDE.md).

## User flow and scope

A protocol engineer selects the exact battery model, firmware, region and verified profile. Using an approved passive observation arrangement, they compare supported readings with an authorized reference. US5000 is the reference target. The exact test unit is still unknown.

The battery adapter owns decoding and emits typed field updates with source identity, interface, timing, units and quality. Unsupported fields stay unavailable. Malformed input records a reason and cannot refresh trusted fields. The registry owns published state. CAN is primary. RS-485 diagnostics enter scope only when documented and approved.

A profile starts unverified. A reviewer links each mapping to authorized evidence before it can be used. Loss of transport changes communication health and starts field expiry. A restored link requires fresh data. Physical monitoring depends on reviewer approval and the hardware evidence register in the PRD.

Depending on exact protocol evidence, the gateway may need to issue a request, initiate or answer a startup handshake, or exchange heartbeats. The battery profile describes allowed actions and expected replies; the shared send policy checks direction, role, current session, profile and deadlines before submission. An unknown initiator, cadence, payload or loss response blocks that active path. A missing reply changes link health according to reviewed rules. Never probe the battery to discover its protocol. See the [evidence register](../protocol-evidence-register.md).

## Requirements

| Requirement | Required behavior |
| --- | --- |
| FR-BAT-001 | Decode only evidenced Pylontech fields with verified units, scaling, direction and native fault semantics. Associate each update with the configured physical source. |
| FR-BAT-002 | Report transport health and rejected frames. Observation of one physical battery must keep inverter transmission disabled. |
| FR-BAT-003 | Support profile-declared battery exchanges only where their roles and messages are verified. Keep battery TX disabled by default and unavailable in monitoring. |

## Acceptance cases

All cases are proposed and unexecuted. Each row links the requirement, criterion and test explicitly. Priority is required within the mode and evidence conditions given in the PRD.

| Requirement | Criterion | Observable outcome | Test | Given and when | Expected evidence | Type and execution |
| --- | --- | --- | --- | --- | --- | --- |
| FR-BAT-001 | AC-BAT-001-01 | Supported fields match the authorized reference within its documented resolution. | AT-BAT-001-01 | Use a fixture or observation from the exact recorded unit. Compare known values, current direction, permissions and native faults. | Comparison records profile revision, fields covered, units, resolution and deviations. Unknown fields remain unavailable. | Integration · approved replay and supervised reference comparison |
| FR-BAT-001 | AC-BAT-001-02 | Invalid input cannot change trusted state. | AT-BAT-001-02 | Supply malformed length, unsupported message, wrong source and an unverified profile after a known-good reading. | Discard reasons are inspectable. The trusted reading and its source timestamp stay intact. | Unit · automate with authorized fixtures |
| FR-BAT-002 | AC-BAT-002-01 | A monitoring disconnect is observable without physical inverter output. | AT-BAT-002-01 | Start approved monitoring, lose and recover the source link while observing health and output policy. | Disconnect and recovery are recorded. Cached permissions do not become fresh on reconnect. Inverter transmission stays disabled. | Integration · automate fault injection and review passive bench evidence when available |
| FR-BAT-003 | AC-BAT-003-01 | Active battery messages require evidence and scoped authority. | AT-BAT-003-01 | With fake transports and a test-only protocol contract, exercise request/reply, handshake and heartbeat events, including an expired response window. Repeat in monitoring, with an unverified exchange and with only inverter-side authority. | Only an explicitly permitted action reaches the bound mock battery sink. Denied cases produce zero submits; timeout is reported and cannot refresh battery evidence. | Mock integration · no device access |
| FR-BAT-002 | AC-BAT-002-02 | Battery-side binding, capability and health are explicit. | AT-BAT-002-02 | Exercise receive-only startup, wrong or aliased interface, bus-off and reconnect through a fake CAN backend. | Misbinding is rejected before open; monitoring has no send capability. Bus failure invalidates affected state; reconnect requires new evidence. | Adapter contract · mock backend |

