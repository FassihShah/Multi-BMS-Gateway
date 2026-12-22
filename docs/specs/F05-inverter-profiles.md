# F05 · Virtual BMS and inverter evidence

Project: Smart Logics Multi-BMS Communication Gateway  
Complexity: Advanced  
Status: In review  
Version: 0.2  
Owner: Smart Logics project owner (scope), technical lead (engineering review)  
Last updated: 2026-12-22  
Based on: [V1 PRD v0.1](../PRD.md) and [project brief](../../CLAUDE.md).

## User flow and scope

In M0 the synthetic inverter peer receives a response through the virtual BMS and safety pipeline. Later, the protocol engineer validates the S6 adapter against documented fixtures, including inbound requests when the verified profile requires them. The peer and profile exchange only traffic for their selected mode.

The versioned inverter profile owns the communication contract and encodes only permitted data. The transport owns final delivery. Independent battery and inverter buses prevent raw forwarding. An unknown profile stays blocked. Evidence may support simulation/replay, then a supervised test for the exact unit after approval. A change of firmware or region reopens the affected evidence. S7 gets a separate compatibility record.

The reference baseline must come from an authorized observation of a working, manufacturer-supported pairing. A verified baseline for the exact units and roles is a prerequisite for physical virtual BMS validation. Synthetic exchanges, replay success alone and S6 evidence applied to S7 cannot satisfy this gate. See [baseline evidence and coverage](../protocol-evidence-register.md).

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
| FR-INV-001 | AC-INV-001-03 | M0 uses only sim-A. | AT-INV-001-03 | Interleave distinct A and B data, then expire A’s permission while B remains healthy. | The peer receives only decisions derived from A. Expiry withholds affected output; B stays visible and never substitutes. | Integration · synthetic peer |
| FR-INV-002 | AC-INV-002-03 | Physical virtual BMS validation requires a reviewed supported-pair baseline. | AT-INV-002-03 | Review capture provenance and coverage against TASK-017. Repeat the readiness review with a missing startup or loss interval, ambiguous direction or different firmware. | Only exact, authorized and reviewed coverage satisfies the baseline gate. Every negative case stays blocked regardless of replay results. Other commissioning approvals remain independent. | Manual evidence review · no physical test |
| FR-INV-001 | AC-INV-001-04 | The inverter adapter enforces its independent binding and send capability. | AT-INV-001-04 | Use fake A/B interfaces and inbound requests. Exercise allowed mock submission, swapped bindings, bus errors, ambiguous send outcome and reopen. | Only the selected inverter endpoint sees permitted output. Invalid bindings fail closed; errors are observable, uncertain sends are not retried and reopen cannot restore authority. | Adapter contract · mock backend |

