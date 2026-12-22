# F03 · Per-device state and simulated aggregation

Project: Smart Logics Multi-BMS Communication Gateway  
Complexity: Advanced  
Status: In review  
Version: 0.2  
Owner: Smart Logics project owner (scope), technical lead (engineering review)  
Last updated: 2026-12-22  
Based on: [V1 PRD v0.1](../PRD.md) and [project brief](../../CLAUDE.md).

## User flow and scope

A test engineer inspects two batteries whose messages share a numeric identifier. The registry associates each reading with its configured device and interface. A fresh voltage update for one battery leaves the age of its current limit untouched.

The registry owns a coherent snapshot per device. Each field has a value, validity, origin and last update. Field quality distinguishes valid, stale, missing, invalid and unsupported. A field becomes fresh only on a valid update for that field. UTC records receipt time and monotonic elapsed time drives expiry. Positive current means charging internally. A verified empty fault list differs from unavailable fault information.

Aggregation consumes snapshots and publishes separate synthetic metrics with their assumptions. A single physical path carries only that battery’s validated data. Multi-device physical composition is outside V1.

**Week 2 synthetic aggregate policy.** A separate scenario explicitly selects the fixed membership {sim-A, sim-B}. M0 continues to select sim-A. Compose one coherent run revision; never drop an unhealthy member or replace it with a cached sample. Use capacity-weighted SoC only with fresh valid SoCs and known positive fixture capacities. Otherwise SoC is unavailable. SoC is diagnostic in this scenario.

For the synthetic peer, evaluate charge and discharge separately. A direction requires both members healthy, all required directional limits/permissions fresh and valid, both permissions true and known empty fault lists. Publish the minimum of the two directional current limits under this artificial policy. Zero is a valid limit; never create a positive allowance from zero. A native fault or unavailable fault evidence withholds ordinary output for both directions. Missing or invalid directional evidence withholds that direction. Preserve source, oldest contributing expiry and reasons. Report other aggregate metrics unavailable unless the fixture defines them. No physical composition uses these rules.

## Requirements

| Requirement | Required behavior |
| --- | --- |
| FR-STATE-001 | Keep independently identifiable, typed snapshots. Preserve field quality, unit, source, order and age through partial or concurrent updates. |
| FR-STATE-002 | Publish synthetic aggregate metrics only when the declared inputs and assumptions make them meaningful. Preserve each constituent snapshot. |

## Acceptance cases

All cases are proposed and unexecuted. Each row links the requirement, criterion and test explicitly. Priority is required within the mode and evidence conditions given in the PRD.

| Requirement | Criterion | Observable outcome | Test | Given and when | Expected evidence | Type and execution |
| --- | --- | --- | --- | --- | --- | --- |
| FR-STATE-001 | AC-STATE-001-01 | Interleaved device readings and field expiry remain independent. | AT-STATE-001-01 | Send overlapping identifiers from two configured sources. Advance a fake clock past one permission’s expiry while its voltage refreshes and the wall clock changes. | Each snapshot keeps the correct device identity. The old permission is stale, the new voltage valid. | Integration · automate with deterministic clock |
| FR-STATE-001 | AC-STATE-001-02 | Unknown, false and zero remain distinguishable and older updates cannot replace newer evidence. | AT-STATE-001-02 | Supply zero current, false permission, absent limit, known empty and unknown faults, then duplicate and superseded updates with known ordering. | Values and qualities remain distinct. Rejected updates do not advance freshness. Concurrent readers see coherent snapshots. | Unit/integration · automate |
| FR-STATE-002 | AC-STATE-002-01 | Known capacities support a defined aggregate; incomplete inputs yield unavailable. | AT-STATE-002-01 | Use synthetic capacities 1 and 3 in the same units with states of charge 20% and 80%. Request capacity-weighted charge, then remove one capacity. | Synthetic result is 65%, then unavailable. Both device readings remain visible. The metric carries simulation provenance. | Unit · automate synthetic examples |
| FR-STATE-002 | AC-STATE-002-02 | Multiple devices cannot enter a physical composition path. | AT-STATE-002-02 | Configure two devices for a single physical operating path. | Configuration or policy rejects the combination before inverter output. | Security · automate with test doubles |
| FR-STATE-002 | AC-STATE-002-03 | Fixed membership and per-direction restrictions survive composition. | AT-STATE-002-03 | Enable Week 2 composition. Give A/B charge limits 12/8 A and valid discharge evidence. Deny B charge, expire B discharge permission, then inject an unknown fault list or disconnect B. Remove one capacity separately. | Initially the synthetic charge cap is 8 A. Charge denial and discharge expiry withhold their respective directions. Fault uncertainty or disconnect blocks both; no member is dropped. Missing capacity alone makes SoC unavailable. Individual snapshots retain their quality. | Integration · fake clock and synthetic sink |

