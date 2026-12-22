# F01 · Laptop simulation and trace replay

Project: Smart Logics Multi-BMS Communication Gateway  
Complexity: Advanced  
Status: In review  
Version: 0.2  
Owner: Smart Logics project owner (scope), technical lead (engineering review)  
Last updated: 2026-12-22  
Based on: [V1 PRD v0.1](../PRD.md) and [project brief](../../CLAUDE.md).

## User flow and scope

An engineer starts the default laptop scenario. Two independently configured synthetic batteries send distinct readings through the gateway. The engineer advances the scenario clock, disconnects one battery, and observes the reason its data expires. Repeating the scenario produces the same decisions.

Simulation owns synthetic inputs and a synthetic inverter peer. Replay takes an authorized trace with recorded ordering and delivers output only to a test sink. Both modes depend on the state, safety and inverter features. Each run starts in one explicit mode and ends with its sinks closed. Test inputs use a visibly artificial profile. Raw captures stay under the access terms set by their owner.

M0 selects **sim-A** as the sole virtual BMS source for the entire run. **sim-B** is independently decoded and visible through diagnostics. Loss or staleness of A must never select B implicitly. The artificial wire formats, units and fault encodings are defined in the [protocol evidence register](../protocol-evidence-register.md).

## Requirements

| Requirement | Required behavior |
| --- | --- |
| FR-SIM-001 | Run a repeatable default simulation with independent identities, a controllable clock, two battery sources and a synthetic inverter peer on an ordinary development machine. |
| FR-SIM-002 | Replay an authorized fixture into a test sink, preserving source labels, order and relative timing. Reject traces whose identity or profile cannot be established. |
| FR-SIM-003 | Integrate independent synthetic A and B decoders via the existing driver contract and profile selection at startup. Core state, normalization contract, safety and virtual BMS must remain reusable. |

## Acceptance cases

All cases are proposed and unexecuted. Each row links the requirement, criterion and test explicitly. Priority is required within the mode and evidence conditions given in the PRD.

| Requirement | Criterion | Observable outcome | Test | Given and when | Expected evidence | Type and execution |
| --- | --- | --- | --- | --- | --- | --- |
| FR-SIM-001 | AC-SIM-001-01 | Repeated runs yield the same device readings and decisions. | AT-SIM-001-01 | Start twice from the same scenario and clock. Interleave both batteries, then disconnect one. | Compare the ordered states and decisions. Only the disconnected battery loses freshness. | Integration · automate on laptop |
| FR-SIM-001 | AC-SIM-001-02 | Starting simulation cannot open any physical interface. | AT-SIM-001-02 | Configure a physical destination in simulation and observe interface-open attempts. | Initialization rejects the configuration before any physical open or send. | Security · automate with instrumented transport |
| FR-SIM-002 | AC-SIM-002-01 | Replay is deterministic and confined to the test sink. | AT-SIM-002-01 | Replay an authorized fixture twice. Then remove its profile association. | Both valid runs agree. The invalid run reports the missing association and emits no approved output. | Integration · automate with approved fixture |
| FR-SIM-003 | AC-SIM-003-01 | Two encodings of the same state normalize identically except for identity and provenance. | AT-SIM-003-01 | Feed A frames 0x501/502 and B frames 0x611/612 representing 51.2 V, 80% SoC, charge/discharge limits 12/8 A, charge allowed, discharge denied and a temperature fault. | Both drivers publish matching canonical fields and fault category, retain their own native codes and identities, and update only fields in the received frame. | Integration · deterministic fixtures |
| FR-SIM-003 | AC-SIM-003-02 | A second driver integrates without changes to core gateway behavior. | AT-SIM-003-02 | Start with A registered. Add B via a driver module, profile and registration/configuration only. Re-run A regression fixtures and the mixed scenario through the normal entry point. | Review changed paths: no edits to registry, normalization contract, safety, aggregation or virtual BMS. A outputs are unchanged; B appears independently. | Integration plus change review · laptop |

