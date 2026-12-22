# F04 · Safety decisions and physical transmission policy

Project: Smart Logics Multi-BMS Communication Gateway  
Complexity: Advanced  
Status: In review  
Version: 0.2  
Owner: Smart Logics project owner (scope), technical lead (engineering review)  
Last updated: 2026-12-22  
Based on: [V1 PRD v0.1](../PRD.md) and [project brief](../../CLAUDE.md).

## User flow and scope

A battery still reports voltage after its native charge permission stops updating. The engineer sees the expired field and the decision reason. The inverter path invalidates any pending permission derived from it. Only a verified, approved device-specific failure policy can define physical behavior.

The safety engine owns the decision for a coherent input snapshot. It evaluates identity, profile, mode, origin, critical-field freshness, native limits, permissions, faults, transport health and authorization. Readiness and permission to transmit are separate. The transport checks proposed output at the actual send boundary, including a change of state since encoding.

At startup the gateway lacks fresh evidence. Monitoring allows observation. Healthy inputs can make a decision ready; suspect data degrades confidence. A fault invalidates affected decisions. Missing authorization, unknown failure behavior or an incompatible mode blocks live output. Restart, mode change and fault recovery require the approved recovery procedure. Native protections remain active throughout.

**Mock supervision.** Use the normal transport send boundary with a spy backend in place of the hardware adapter. Use a fixture-only verified-profile stand-in, mock physical provenance and a fake commissioning session bound to this run, interface and action. These inputs exist only in an isolated harness with no hardware backend or device handles. Ordinary authority ends on a fault. A documented fault response, if any, has separate, current authorization and profile conditions.

## Requirements

| Requirement | Required behavior |
| --- | --- |
| FR-SAFE-001 | Produce an explicit decision with reasons. Respect independent native charge and discharge permissions, critical limits and fault evidence. |
| FR-SAFE-002 | Enforce mode, provenance, current decision and authorization at the send boundary with physical transmission disabled by default and unavailable in M0. |
| FR-SAFE-003 | Invalidate pending output after faults, mode changes or restarts. Require approved recovery before re-enabling physical output. |

## Acceptance cases

All cases are proposed and unexecuted. Each row links the requirement, criterion and test explicitly. Priority is required within the mode and evidence conditions given in the PRD.

| Requirement | Criterion | Observable outcome | Test | Given and when | Expected evidence | Type and execution |
| --- | --- | --- | --- | --- | --- | --- |
| FR-SAFE-001 | AC-SAFE-001-01 | Fresh permitted data can produce only a decision within the evidenced limits. | AT-SAFE-001-01 | Provide a complete healthy synthetic snapshot, then separately deny charge, remove a critical limit, expire a permission and inject a native fault. | Decision records the reason for each restriction and never grants a native prohibition or invents a limit. | Unit · automate decision table |
| FR-SAFE-002 | AC-SAFE-002-01 | Only the permitted sink can receive the authorized decision. | AT-SAFE-002-01 | Exercise simulation, replay, passive monitoring and supervised mode with a test transport. Substitute a simulated or unidentified source, wrong profile and missing authorization. | Each permitted simulation or replay reaches only its respective test sink. Every disallowed physical attempt is rejected at the boundary. | Security/integration · automate without physical devices |
| FR-SAFE-002 | AC-SAFE-002-02 | A decision invalidated between encoding and send cannot escape. | AT-SAFE-002-02 | Pause a queued output, advance the clock through expiry or drop the transport, then resume delivery. | Sink records no send of the invalidated proposal. Diagnostics record why. | Integration · automate with deterministic interleaving |
| FR-SAFE-003 | AC-SAFE-003-01 | Recovery cannot silently resume physical transmission. | AT-SAFE-003-01 | In a simulated bench harness, trigger a fault, reconnect, restart and change modes. Leave recovery authorization absent. | Previous approvals do not resume output. Unknown failure policy blocks live activation; recovery events remain inspectable. | Integration · automate fault/restart matrix |
| FR-SAFE-002 | AC-SAFE-002-03 | A valid supervised grant permits exactly the matched submission. | AT-SAFE-002-03 | In the harness, present fresh required inputs, explicit permissions, correct interface/profile and a valid grant. Submit one proposal. Repeat with wrong source, interface or run. | Exactly one submit on the matching mock backend in the positive case and zero in each negative case. No physical interface is opened. | Mock integration |
| FR-SAFE-002 | AC-SAFE-002-04 | Expired or revoked authority cannot submit a pending proposal. | AT-SAFE-002-04 | Pause after encode. In separate runs advance the clock to grant expiry, revoke the grant, or expire a required field just before final submission. | Each run records zero backend submissions and its specific denial reason, including at the expiry boundary. | Mock integration · deterministic interleaving |
| FR-SAFE-003 | AC-SAFE-003-02 | Only a separately authorized approved fault response may pass. | AT-SAFE-003-02 | Inject a fixture fault with an explicitly authorized test response. Repeat with absent policy, expired response authority and a queued ordinary message. | Only the defined response reaches the mock backend once in the positive case. All other submissions are denied; ordinary authority stays invalid. | Mock integration · no live frames |

