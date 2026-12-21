# F05 · Virtual BMS and inverter evidence

Project: Smart Logics Multi-BMS Communication Gateway  
Complexity: Advanced  
Status: Approved  
Version: 0.1  
Owner: Smart Logics project owner (scope), technical lead (engineering review)  
Last updated: 2026-12-17  
Based on: [V1 PRD v0.1](../PRD.md) and [project brief](../../CLAUDE.md).

## User flow and scope

In M0 the synthetic inverter peer receives a response through the virtual BMS and safety pipeline. Later, the protocol engineer validates the S6 adapter against documented fixtures, including inbound requests when the verified profile requires them. The peer and profile exchange only traffic for their selected mode.

The versioned inverter profile owns the communication contract and encodes only permitted data. The transport owns final delivery. Independent battery and inverter buses prevent raw forwarding. An unknown profile stays blocked. Evidence may support simulation/replay, then a supervised test for the exact unit after approval. A change of firmware or region reopens the affected evidence. S7 gets a separate compatibility record.

## Requirements

| Requirement | Required behavior |
| --- | --- |
| FR-INV-001 | Implement an artificial inverter exchange for M0 and a separately selected, verified S6 profile for authorized simulation/replay. |
| FR-INV-002 | Assess S6 physical operation only under the approved single-battery test plan and verified failure policy. Assess S7 independently and record the extent of evidence. |

## Acceptance cases

All cases are proposed and unexecuted. Each row links the requirement, criterion and test explicitly. Priority is required within the mode and evidence conditions given in the PRD.

| Requirement | Criterion | Observable outcome | Test | Given and when | Expected evidence | Type and execution |
| --- | --- | --- | --- | --- | --- | --- |
| FR-INV-001 | AC-INV-001-01 | The synthetic peer receives only allowed synthetic messages. | AT-INV-001-01 | Run a healthy M0 scenario, then invalidate a critical permission and repeat the exchange. | Peer sees only authorized synthetic output. No vendor compatibility claim is generated. | Integration · automate on laptop |
| FR-INV-001 | AC-INV-001-02 | S6 exchange matches supported documented behavior. | AT-INV-001-02 | Replay authorized fixtures for required directions, cadence, fault handling and startup; repeat with missing mappings or wrong profile. | Reviewer can match each supported exchange to its source and tolerance. Missing evidence blocks the affected profile; no synthetic fallback occurs. | Integration · automate verified fixtures and review mapping |
| FR-INV-002 | AC-INV-002-01 | A live S6 claim requires evidence for the exact configuration. | AT-INV-002-01 | Given commissioning approval, reviewers compare inverter recognition, operating limits, loss/recovery behavior and timing with the approved baseline. | Record exact units, evidence and deviations. Without approval or evidence the physical criterion stays blocked. | Manual · qualified supervised assessment only |
| FR-INV-002 | AC-INV-002-02 | S7 status depends on S7 evidence. | AT-INV-002-02 | Present an S6 result but no exact S7 evidence; later review S7-specific materials if available. | S7 remains unverified or blocked until its own evidence supports a narrower or stronger claim. | Manual · compatibility matrix review |

