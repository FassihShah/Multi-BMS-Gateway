# Smart Logics Multi-BMS Gateway V1 product requirements

Project: Smart Logics Multi-BMS Communication Gateway  
Complexity: Advanced  
Status: In review  
Version: 0.2  
Owner: Smart Logics project owner (scope), technical lead (engineering review)  
Last updated: 2026-12-22  
Based on: [project brief of 17 December 2026](../CLAUDE.md) and the owner's selection of full four-week V1 with M0 first.

## Outcome and success

Smart Logics needs to translate the information a battery management system (BMS) provides into the battery profile an inverter expects. The immediate users are integration engineers who need to see which data the gateway trusted, what decision followed, and whether a result came from simulation or real equipment. Protocol communication alone cannot establish electrical compatibility.

**M0 is the first delivery milestone.** On a laptop, two artificial protocols use distinct drivers to produce the same normalized contract. The virtual BMS selects sim-A only; sim-B remains independently visible. Week 2 adds an explicitly selected fixed-membership synthetic aggregate. A synthetic inverter receives permitted output through the safety checks. When a critical permission expires while voltage updates continue, the stale permission is visible through the local API and the peer receives no newly authorized output based on it. A developer must be able to reproduce both cases without purchasing equipment.

**The four-week V1 target** adds verified Pylontech decoding, a verified Solis S6 profile, a local engineering dashboard and evidence for handover. The team may finish with a limited simulation/read-only demonstration if documents or approvals are unavailable. Every hardware-dependent claim retains its own status. Smart Logics reviews the demonstrated scope at handover.

## People, systems and access

| Actor | Need and authority |
| --- | --- |
| Smart Logics project owner | Approves product scope and accepts the stated handover outcome and limitations. |
| Integration engineer | Runs laptop scenarios and authorized replay, inspects snapshots and compares them with reference readings. Exports diagnostics only within the approved access policy. |
| Technical lead | Reviews profile evidence, thresholds, architecture and release evidence. Records which claims apply to which unit and firmware. |
| Qualified electrical reviewer and authorized bench operator | Reviewer approves the physical arrangement, protection, failure behavior and procedure. Operator works within the documented authorization for the specific test. |
| Battery and inverter | Battery supplies native permissions, faults and limits. The inverter communicates through its verified profile. Native protections remain independent. |
| Diagnostic reader | Views local telemetry and events. Read access grants no physical control or commissioning authority. |

## Scope, priorities and release sequence

| Window | Intended outcome | Evidence dependency |
| --- | --- | --- |
| Week 1 · M0 first | Reproducible synthetic end-to-end run, two devices, safe output decisions, read-only API, negative tests and CI. In parallel, identify bench equipment and request authorized profiles. | Laptop only for M0. Hardware unknowns go in the evidence register. |
| Week 2 | Refine field-level state, simulated aggregation, communication health and diagnostic coverage. Decode supported Pylontech fields where documented. | Actual decoding and reference comparisons require verified mappings or approved fixtures. |
| Week 3 | Exercise safety and inverter contracts in simulation/replay, complete the dashboard and bounded event logging, review bench readiness. | A verified S6 exchange requires exact profile evidence; synthetic tests remain independently useful. |
| Week 4 | Demonstrate accepted scenarios, finish the compatibility matrix and handover. Conduct only approved S6 tests; assess S7 separately. | Physical test and any proposed 72-hour endurance run depend on approval, equipment and time. |

The physical target is one Pylontech battery (US5000 development reference) and one Solis S6 low-voltage hybrid inverter. S7 is a separate assessment. CAN is primary. A Raspberry Pi 4B and two independent isolated CAN interfaces are proposed for the prototype. Optional RS-485 diagnostics require documentation and approval. Exact models, regional profiles and firmware are unconfirmed.

**Excluded from V1:** live multi-battery or mixed-brand operation, high-voltage systems, changes to power electronics or native protections, certification, production installation, remote control, commercial cloud services, mobile apps and fleet management. Multiple additional manufacturers belong to V2.

## Feature index

These linked specifications own the functional requirements, operating states, acceptance criteria and proposed tests. M0 includes only the synthetic paths and the local snapshot API; the physical and replay capabilities have independent evidence requirements.

| Feature and acceptance cases | M0 | Full V1 |
| --- | --- | --- |
| [F01 · Simulation and replay](specs/F01-simulation-and-replay.md) | Deterministic two-battery scenario | Authorized trace replay into a test sink |
| [F02 · Battery acquisition](specs/F02-battery-acquisition.md) | Artificial inputs from F01 | Verified single-battery acquisition, passive monitoring and evidence-gated battery exchanges |
| [F03 · Device state](specs/F03-device-state.md) | Independent snapshots and field freshness | Separate synthetic aggregate and validated single-battery state |
| [F04 · Safety and transmission](specs/F04-safety-and-transmission.md) | Deterministic decisions, physical output unavailable | Send-boundary checks, fault handling and approved recovery |
| [F05 · Inverter profiles](specs/F05-inverter-profiles.md) | Synthetic peer and virtual BMS | Verified S6 simulation/replay, conditional supervised S6 test, independent S7 assessment |
| [F06 · Engineering diagnostics](specs/F06-engineering-diagnostics.md) | Local read-only gateway and battery API | Dashboard, events and authorized export |

## Operating modes and evidence

| Mode | Inputs and allowed destination | What a passing test can establish |
| --- | --- | --- |
| Simulation (default) | Synthetic batteries to a synthetic inverter peer | Software behavior under declared synthetic assumptions |
| Replay | Authorized recorded trace to a test sink | Repeatable handling of the covered observations |
| Live monitoring | Approved passive acquisition from one verified source; physical inverter transmission disabled | Read-only field coverage and communication health for the recorded unit |
| Supervised live (disabled by default) | One verified battery and one inverter on separate interfaces. Each outgoing exchange requires verified behavior and authority for that endpoint | Only the exact configuration, conditions and behavior witnessed in the approved test |

Modes are mutually exclusive. The operator cannot select a mode or authorize physical output through the diagnostic interface. Incomplete evidence for a critical field blocks authorization. Physical fault response, including whether silence is acceptable, requires device-specific evidence.

## Cross-cutting acceptance tests

All tests below and in the feature specifications are **proposed, unexecuted**. Each row relates the requirement, acceptance criterion and test explicitly. All rows are required for the applicable release claim.

| Requirement and purpose | Criterion and observable outcome | Proposed test, fixture, action and expected evidence | Method |
| --- | --- | --- | --- |
| NFR-OPS-001 · Reproducible, offline runtime | AC-OPS-001-01 · A fresh supported laptop can run M0 from the documented setup, with no physical devices and no internet needed during operation. | AT-OPS-001-01 · Install pinned prerequisites using the handover instructions, disconnect internet, run the normal scenario and inject a stale permission. Verify both devices, API readings and corresponding decisions. | Integration · clean-environment smoke test |
| NFR-REL-001 · Isolate communication from diagnostic failures | AC-REL-001-01 · Storage failure, unavailable UI or a full queue is observable and cannot preserve stale output authority. | AT-REL-001-01 · Stall a reader, inject a full queue and a write failure while a critical field expires. Check bounded behavior, decision reasons and invalidation at send. | Integration · deterministic fault injection |
| NFR-PERF-001 · Verify timing and resource headroom for physical use | AC-PERF-001-01 · Reviewers have target-device measurements of cadence, jitter, delayed processing, missed deadlines, CPU, memory, storage and temperature against the applicable approved criteria. | AT-PERF-001-01 · Given verified timing limits and the intended Pi, exercise expected load, disconnect and reconnect. Record measured distributions and every missed deadline. Missing thresholds or evidence block timing qualification. | Performance · instrumented platform run and review |
| NFR-SEC-001 · Protect diagnostics and evidence | AC-SEC-001-01 · Default access is local and least privilege. Logs, fixtures and standard exports omit secrets and restricted vendor payloads. | AT-SEC-001-01 · Inspect default listeners and permissions. Seed recognizable test secrets/restricted markers, exercise logging and export, and verify access denials and absence from shareable output. | Security · automated checks and configuration review |
| NFR-AUD-001 · Preserve a reviewable decision history | AC-AUD-001-01 · Reviewers can trace each compatibility claim to exact equipment, region, profile revision, date, mode, tested fields, results, reviewer and blockers. | AT-AUD-001-01 · Sample a supported field, a denied output and an untested S7 claim. Follow each record to its source or explicit evidence gap. Check retention and export settings against the approved local policy. | Manual · handover evidence review |
| NFR-UX-001 · Make unsafe or unavailable states legible | AC-UX-001-01 · Readers can identify active mode, field units, stale or missing values and faults using text and keyboard navigation. | AT-UX-001-01 · Inspect the dashboard in healthy, offline and fault scenarios using the keyboard with color cues removed. Locate the affected device, stale field and reason. | Manual · engineering UI walkthrough |

## Data, obligations and open evidence

The registry keeps per-device identity, profile, source mode, units, receipt time, age and field quality. The aggregate, safety decision and inverter-facing output have distinct meanings. The local event store has bounded retention; exact retention and export roles are due at design review. Preserve evidence required for the handover under its approved access terms. Cloud collection and customer personal data are outside the stated scope. Captures, device identifiers, credentials and vendor documents need access controls proportionate to their contents.

| Unresolved input | Owner and evidence needed | Blocks |
| --- | --- | --- |
| Exact units, firmware, region, supported profile and permitted use | Integration engineer obtains device labels, documentation revisions, authorized fixtures, regional compatibility/warranty information and applicable licenses. | Real profile implementation or claims for affected fields; distribution where rights are unresolved |
| Bus roles, supported fields, limits, deadlines and failure/recovery policy | Technical lead and electrical reviewer approve exact critical fields, scaling, timing tolerances, startup and fault expectations against device evidence. | Live activation and affected verified-profile tests |
| Safe bench arrangement and passive monitoring method | Electrical reviewer approves isolation, instrumentation, commissioning and stop/recovery procedure. Record operator and scope for each test. | Physical observation or transmission as applicable |
| S7 equivalence and endurance window | Review S7-specific evidence; schedule an endurance run only with authorization and a feasible window. | Those individual claims |
| Storage limits, event access, target resource budgets and named signatories | Technical lead and project owner record settings, reviewers and acceptance thresholds by the relevant review. | Deployment or handover claims to which they apply |

The [protocol evidence register](protocol-evidence-register.md) owns message-level evidence for both directions, including possible battery requests, handshakes and heartbeats. Physical TX on both interfaces defaults to disabled. Before physical virtual BMS validation, require a reviewed baseline trace of the working manufacturer-supported exact pairing covering startup, steady exchange, limits, faults and loss/recovery. Missing evidence blocks the affected physical claim.

These gaps do not block M0 or review of these product requirements. No profile numbers, hardware tolerances, regulatory certification, availability SLA or pricing are assumed.

## Release acceptance and signoff

The original acceptance IDs remain the stakeholder anchors. Use the linked feature tests and the cross-cutting tests above to collect evidence. A missing prerequisite is recorded as **blocked**, and a test that has not run is **unexecuted**.

| Stakeholder ID | Required review evidence |
| --- | --- |
| AC-01 · Battery readings | F02 reference comparison and F03 validity tests establish supported fields, resolution and unavailable values. |
| AC-02 · Inverter profile | F05 records S6 verified replay, supervised evidence if approved, and an independent S7 row. Recognition alone cannot establish safe charge/discharge behavior. |
| AC-03 · Failure policy | F03/F04 exercise stale or invalid data, native faults, mode errors and restart. NFR-OPS-001 and NFR-REL-001 cover offline operation and diagnostic failures. |
| AC-04 · Extensibility and endurance | F01/F03 demonstrate independent simulated sources. Record any approved 72-hour run with duration, configuration and failures, or its reason for deferral. |
| AC-05 · Diagnostics | F06 and NFR-UX-001 verify readable state, freshness, errors and provenance with no control surface. |
| AC-06 · Handover | Reproduce the build and collect source, configuration, verified driver contracts and mappings, matrix, BOM, installation/troubleshooting instructions, test results, limitations, licenses and V2 recommendations. Mark actual Pi deployment status. |

The technical lead reviews test evidence and limitations. The qualified electrical reviewer signs the applicable physical gates before any supervised test. The Smart Logics project owner reviews the four-week outcome with those claims and blockers visible. A simulation-only handover establishes software behavior; any read-only or supervised claim needs its corresponding evidence.

**Product approval.** On 2026-12-17 the project owner approved the Advanced tier and V1 PRD v0.1, including F01–F06, and authorized the architecture stage. The approved scope covers four weeks with M0 first. Physical commissioning has a separate approval gate.
