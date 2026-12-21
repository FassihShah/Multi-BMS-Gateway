# F01 · Laptop simulation and trace replay

Project: Smart Logics Multi-BMS Communication Gateway  
Complexity: Advanced  
Status: Approved  
Version: 0.1  
Owner: Smart Logics project owner (scope), technical lead (engineering review)  
Last updated: 2026-12-17  
Based on: [V1 PRD v0.1](../PRD.md) and [project brief](../../CLAUDE.md).

## User flow and scope

An engineer starts the default laptop scenario. Two independently configured synthetic batteries send distinct readings through the gateway. The engineer advances the scenario clock, disconnects one battery, and observes the reason its data expires. Repeating the scenario produces the same decisions.

Simulation owns synthetic inputs and a synthetic inverter peer. Replay takes an authorized trace with recorded ordering and delivers output only to a test sink. Both modes depend on the state, safety and inverter features. Each run starts in one explicit mode and ends with its sinks closed. Test inputs use a visibly artificial profile. Raw captures stay under the access terms set by their owner.

## Requirements

| Requirement | Required behavior |
| --- | --- |
| FR-SIM-001 | Run a repeatable default simulation with independent identities, a controllable clock, two battery sources and a synthetic inverter peer on an ordinary development machine. |
| FR-SIM-002 | Replay an authorized fixture into a test sink, preserving source labels, order and relative timing. Reject traces whose identity or profile cannot be established. |

## Acceptance cases

All cases are proposed and unexecuted. Each row links the requirement, criterion and test explicitly. Priority is required within the mode and evidence conditions given in the PRD.

| Requirement | Criterion | Observable outcome | Test | Given and when | Expected evidence | Type and execution |
| --- | --- | --- | --- | --- | --- | --- |
| FR-SIM-001 | AC-SIM-001-01 | Repeated runs yield the same device readings and decisions. | AT-SIM-001-01 | Start twice from the same scenario and clock. Interleave both batteries, then disconnect one. | Compare the ordered states and decisions. Only the disconnected battery loses freshness. | Integration · automate on laptop |
| FR-SIM-001 | AC-SIM-001-02 | Starting simulation cannot open any physical interface. | AT-SIM-001-02 | Configure a physical destination in simulation and observe interface-open attempts. | Initialization rejects the configuration before any physical open or send. | Security · automate with instrumented transport |
| FR-SIM-002 | AC-SIM-002-01 | Replay is deterministic and confined to the test sink. | AT-SIM-002-01 | Replay an authorized fixture twice. Then remove its profile association. | Both valid runs agree. The invalid run reports the missing association and emits no approved output. | Integration · automate with approved fixture |

