# Provisional hardware list

Project: Smart Logics Multi-BMS Communication Gateway  
Owner: Project owner (inventory), technical lead (qualification) · Status: Open, TASK-005 · Updated: 2026-12-22

M0 and replay need only a laptop. **Buy nothing until the inventory below is filled in** and the part is shown to be missing and suitable. Candidate parts and prices checked on 2026-12-21 are in the [cost model](costing/cost-model.md).

Inventory values: owned, loaned, missing, or not inventoried.

## Gateway

| Item | Needed for | Inventory | Suitability still to check |
| --- | --- | --- | --- |
| Raspberry Pi 4B | Pi qualification, physical work | Not inventoried | Memory and timing under load |
| Dual-channel isolated CAN interface | Physical CAN on both sides | Not inventoried | Isolation between the two channels and from the host |
| Power supply | Pi | Not inventoried | Approved power arrangement and local plug |
| microSD card or other storage | OS and event store | Not inventoried | Write endurance for the measured load |
| Enclosure | Pi and interface | Not inventoried | Connector clearance and cooling |

## Bench

| Item | Needed for | Inventory | Condition |
| --- | --- | --- | --- |
| Battery, exact unit | Observation and supervised test | Not inventoried | Recorded in the [matrix](compatibility-matrix.md) |
| S6 inverter, exact unit | Supported-pair baseline and test | Not inventoried | Recorded in the matrix |
| S7 inverter, exact unit | Separate assessment | Not inventoried | Optional for the S7 disposition |
| Manufacturer-approved communication leads | Any connection | Not inventoried | Model-specific; no pinout is assumed here |
| Independent CAN analyzer | Baseline observation | Not inventoried | Passive observation must be confirmed |
| Protection, isolation and instrumentation | Any live test | Not inventoried | Specified by the electrical reviewer |
| Isolated RS-485 adapter | Diagnostics only | Not inventoried | Only if a documented profile needs it |
