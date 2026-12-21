# F04 · Safety decisions and physical transmission policy

Project: Smart Logics Multi-BMS Communication Gateway  
Complexity: Advanced  
Status: Approved  
Version: 0.1  
Owner: Smart Logics project owner (scope), technical lead (engineering review)  
Last updated: 2026-12-17  
Based on: [V1 PRD v0.1](../PRD.md) and [project brief](../../CLAUDE.md).

## User flow and scope

A battery still reports voltage after its native charge permission stops updating. The engineer sees the expired field and the decision reason. The inverter path invalidates any pending permission derived from it. Only a verified, approved device-specific failure policy can define physical behavior.

The safety engine owns the decision for a coherent input snapshot. It evaluates identity, profile, mode, origin, critical-field freshness, native limits, permissions, faults, transport health and authorization. Readiness and permission to transmit are separate. The transport checks proposed output at the actual send boundary, including a change of state since encoding.

At startup the gateway lacks fresh evidence. Monitoring allows observation. Healthy inputs can make a decision ready; suspect data degrades confidence. A fault invalidates affected decisions. Missing authorization, unknown failure behavior or an incompatible mode blocks live output. Restart, mode change and fault recovery require the approved recovery procedure. Native protections remain active throughout.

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
| FR-SAFE-002 | AC-SAFE-002-01 | Only the permitted sink can receive the authorized decision. | AT-SAFE-002-01 | Exercise simulation, replay, passive monitoring and supervised mode with a test transport. Substitute a simulated or unidentified source, wrong profile and missing authorization. | Only valid simulation/replay reaches its respective test sink. Every disallowed physical attempt is rejected at the boundary. | Security/integration · automate without physical devices |
| FR-SAFE-002 | AC-SAFE-002-02 | A decision invalidated between encoding and send cannot escape. | AT-SAFE-002-02 | Pause a queued output, advance the clock through expiry or drop the transport, then resume delivery. | Sink records no send of the invalidated proposal. Diagnostics record why. | Integration · automate with deterministic interleaving |
| FR-SAFE-003 | AC-SAFE-003-01 | Recovery cannot silently resume physical transmission. | AT-SAFE-003-01 | In a simulated bench harness, trigger a fault, reconnect, restart and change modes. Leave recovery authorization absent. | Previous approvals do not resume output. Unknown failure policy blocks live activation; recovery events remain inspectable. | Integration · automate fault/restart matrix |

