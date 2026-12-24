# Smart Logics gateway delivery phases and tickets

Project: Smart Logics Multi-BMS Communication Gateway  
Complexity: Advanced  
Status: In review  
Version: 0.3  
Owner: Smart Logics technical lead (delivery), project owner (handover)  
Last updated: 2026-12-24  
Based on: [Approved V1 PRD and F01–F06](PRD.md), [architecture](architecture.md), [operations](operations.md), [design](design.md) and [engineering rules](rules.md). Companion: [Deployment cost model](costing/cost-model.md).

## Delivery objective and gates

The first demonstrable result is M0. A reviewer starts the gateway offline on a laptop, sees two distinct synthetic batteries, observes a permitted synthetic reply, then sees charging withheld when a permission expires while voltage stays fresh. The four-week outcome adds diagnostic views, evidence-backed profiles and the handover. Each hardware claim has its own prerequisites. See [execution memory](memory.md) for ticket status and observed results.

| Window from authorized kickoff | Milestone and base effort | Exit evidence |
| --- | --- | --- |
| Week 1 | M0, 42 hours. Equipment and documentation intake, 12 hours in parallel. | Reproducible clean install, local API, two independent sources, permitted and rejected outputs, no physical opens. Publish evidence gaps for each device. |
| Week 2 | Device state, replay, Pylontech and bounded event history, 86 hours, including baseline R&D and battery adapter. | Separate synthetic aggregate, authorized replay where available, protected event export, field coverage and outstanding blockers. |
| Week 3 | Read-only UI, failure handling and S6 replay, 76 hours, including inverter adapter. | Dashboard shows stale or unavailable evidence, send and recovery tests reject invalid authority, reviewer records S6 replay coverage or blockers. |
| Week 4 | Pi qualification, conditional S6 test, independent S7 disposition and handover, 48 hours. | Restore report and timing data where available. Release manifest and exact-unit matrix record scope demonstrated, failed, unexecuted or blocked. |

The schedule allocates **264 person-hours** across four weeks (54 / 86 / 76 / 48), up 52 from 212. Added estimates: 6 hours for the second driver, 4 for aggregate safety cases, 6 for mock authorization cases, 12 each for baseline R&D and the two CAN adapter tickets. Week 1’s serial M0 path now needs 42 hours before review delays; it exceeds a single 40-hour calendar week unless independent fixture/API preparation overlaps. Week 2 needs more than two full-time equivalents. These are scheduling conflicts: confirm parallel capacity and authorized trace availability or record the missed milestone/blocked physical claim; retain the four-week cutoff. Confirm overlapping contributor and reviewer availability at kickoff. Ticket hours are used for scheduling only. M0 uses the existing laptop. For later physical tests, inventory owned or loaned equipment in TASK-005 and price only missing approved items.

## Dependencies that affect the date

- The M0 critical path is TASK-001 → TASK-002 → TASK-003 → TASK-004. TASK-005 can start independently. Exact equipment, protocol rights and purchasing do not block M0.
- After M0, state and diagnostics can progress with synthetic fixtures. TASK-007 can develop the replay path with artificial recordings, but needs an authorized trace to close its real replay case. TASK-008 and TASK-012 depend on evidence for their own profile.
- For physical S6, prerequisites converge at TASK-014: validated single-battery acquisition, safety and recovery, verified S6 replay, Pi qualification and written bench approval. TASK-011 defines the gate in isolation. TASK-013 integrates the later hardware-capable build and validates its interface binding and submission timing in a permitted environment. Only TASK-014 may exercise physical inverter output under supervision.
- Start release preparation while equipment work is pending. TASK-016 needs a result or an explicit blocker for every conditional claim before signoff. A late vendor response cannot turn the timebox into an implied compatibility claim. S7 assessment produces an independent disposition even when evidence is missing.

## Ticket register

Week numbers are target windows. **P0** protects the first demonstration, safety or handover. **P1** is required for the stated V1 capability under its applicable evidence conditions. “Conditional” identifies work whose completion depends on specific equipment, data or approval. Estimates include implementation, tests and routine review.

| Ticket | Week | Scope | Priority | Proposed owner | Depends on | Hours |
| --- | --- | --- | --- | --- | --- | --- |
| TASK-001 · Create the simulation-only package and CI | 1 | M0 | P0 | Platform engineer | None | 6 |
| TASK-002 · Publish two independent battery snapshots | 1 | M0 | P0 | Core engineer | TASK-001 | 16 |
| TASK-003 · Deliver a synthetic inverter reply through safety checks | 1 | M0 | P0 | Core engineer | TASK-002 | 12 |
| TASK-004 · Demonstrate M0 through the normal entry point | 1 | M0 | P0 | API and verification engineer | TASK-003 | 8 |
| TASK-005 · Identify exact equipment and evidence gaps | 1 | V1 | P0 | Protocol lead | None | 12 |
| TASK-006 · Publish a distinct simulated aggregate | 2 | V1 | P1 | Core engineer | TASK-002 | 16 |
| TASK-007 · Replay authorized traces into a test sink | 2 | V1 | P1 | Protocol engineer | TASK-002, TASK-005 | 12 |
| TASK-008 · Decode verified Pylontech telemetry | 2 | Conditional | P1 | Protocol engineer | TASK-005, TASK-007, TASK-018 | 18 |
| TASK-009 · Record bounded events and expose protected export | 2 | V1 | P1 | API and verification engineer | TASK-004 | 16 |
| TASK-010 · Show field quality and decision evidence on the dashboard | 3 | V1 | P1 | Frontend engineer | TASK-006, TASK-009 | 22 |
| TASK-011 · Prove revocation, restart and overload behavior | 3 | V1 | P0 | Core engineer | TASK-003, TASK-009 | 24 |
| TASK-012 · Verify the S6 inverter profile in replay | 3 | Conditional | P1 | Protocol engineer | TASK-003, TASK-005, TASK-007 | 18 |
| TASK-013 · Qualify the Pi and rehearse recovery | 4 | Conditional | P1 | Platform engineer | TASK-009, TASK-011, TASK-018, TASK-019 | 16 |
| TASK-014 · Assess one physical S6 pairing under supervision | 4 | Conditional | P1 | Authorized bench operator | TASK-008, TASK-011, TASK-012, TASK-013, TASK-017 | 12 |
| TASK-015 · Publish the independent S7 assessment | 4 | V1 | P1 | Protocol lead | TASK-005 | 6 |
| TASK-016 · Release the demonstrated scope and evidence | 4 | V1 | P0 | Technical lead | TASK-004, TASK-006, TASK-009, TASK-010, TASK-011, TASK-015 | 14 |
| TASK-017 · Obtain and verify supported-pair baseline | 2 | Conditional | P0 | Protocol lead with electrical reviewer | TASK-005 | 12 |
| TASK-018 · Develop battery-side CAN adapter | 2 | V1 | P0 | Embedded engineer | TASK-001, TASK-005 | 12 |
| TASK-019 · Develop inverter-side CAN adapter | 3 | V1 | P0 | Embedded engineer | TASK-003, TASK-018 | 12 |

## Ticket scope and definition of done

Expected modules and records are implementation targets. Each ticket has the scope described here, the dependencies and owner above, and the explicit requirement/criterion/test links in the matrix below. All tickets exclude uncited capabilities and preserve the approved physical gates.

### TASK-001 · Create the simulation-only package and CI

Status: In review, merged into `main`. Local startup and acceptance checks passed on Windows, and hosted CI passed for `709ba07`.

Add the install manifest, mode validation, a fake clock interface and a clean-install CI job. Physical adapters are absent from the M0 runtime.

Expected work in Package entry point, settings, CI, installation notes.

**Done when:** A fresh environment starts the synthetic profile. An explicitly physical destination fails before an adapter opens. Record AT-SIM-001-02 at the evidence level reached.

### TASK-002 · Publish two independent battery snapshots

Status: In review, merged into `main`. Local acceptance checks and hosted CI passed. Peer review is to be recorded.

Register independent A and B drivers per the evidence register. Verify equivalent normalized fields and add-driver isolation under AT-SIM-003-01/02. Feed interleaved artificial frames from two configured devices into the typed registry. Track provenance, units, field age and ordered updates. Use a deterministic clock.

Expected work in Simulator, synthetic decoder, registry, field-quality tests.

**Done when:** Repeating a run gives the same device states. A voltage refresh leaves a stale permission stale. Zero, false and missing remain distinct. Record AT-SIM-001-01, AT-STATE-001-01, AT-STATE-001-02 at the evidence level reached.

### TASK-003 · Deliver a synthetic inverter reply through safety checks

Status: In review, merged into `main`. Local acceptance checks and hosted CI passed. Peer review is to be recorded.

Select sim-A alone for M0; retain sim-B only in diagnostics. Exercise AT-INV-001-03. Evaluate native flags, limits and faults. Encode synthetic state and submit only through the policy gate to an in-process peer. Keep live encoding outside this ticket.

Expected work in Safety evaluator, inverter profile interface, synthetic peer.

**Done when:** A healthy synthetic exchange succeeds. A withheld or expired permission cannot authorize the affected output, including when it expires between encoding and submission. Record AT-SAFE-001-01, AT-SAFE-002-02, AT-INV-001-01 at the evidence level reached.

### TASK-004 · Demonstrate M0 through the normal entry point

Status: In review, merged into `main`. Local checks and hosted CI passed. The offline reproduction on a fresh laptop and peer review are pending.

Expose local read-only gateway and battery snapshots. Publish the laptop command and demonstrate the stale-permission case with the peer and API. Dashboard work starts later.

Expected work in Local API, snapshot publication, smoke tests, README.

**Done when:** A reviewer reproduces M0 offline after installation and records both device IDs, provenance, decision reason and observed sink output. Record AT-OPS-001-01, AT-DIAG-001-01 at the evidence level reached.

### TASK-005 · Identify exact equipment and evidence gaps

Status: Open. The [matrix](compatibility-matrix.md) and [hardware list](hardware-bom.md) record the gaps and owner roles. Unit identity, inventory, named owners and landed prices are still needed.

Record exact units, firmware, region, access rights, profile sources and review owners. Mark each required gateway and bench item as owned, loaned or missing. Compare landed prices for missing approved parts. Request missing evidence through the project owner. No connection or purchase is needed to make the register.

Expected work in Compatibility matrix, profile evidence register, provisional BOM.

**Done when:** Each target and unknown has an owner, status and next evidence source. The reviewer can distinguish a documented field from a stakeholder assertion. Record AT-AUD-001-01 at the evidence level reached.

### TASK-006 · Publish a distinct simulated aggregate

Status: In review, merged into `main`. Local checks and hosted CI passed. Peer review is pending.

Exercise the explicit Week 2 fixed-membership safety policy in F03 and AT-STATE-002-03. Implement only defined synthetic composition with documented inputs. Keep per-device state intact and reject multi-device configuration on any physical path.

Expected work in Aggregation, settings, snapshot contracts.

**Done when:** Synthetic capacity weighting matches the approved fixture. Removing a capacity yields unavailable. The invalid physical configuration reaches no sink. Record AT-STATE-002-01, AT-STATE-002-02 at the evidence level reached.

### TASK-007 · Replay authorized traces into a test sink

Status: In review for artificial traces, merged into `main`. Local checks and hosted CI passed. The real-trace case is blocked: no permitted recording and no verified real profile exist. Peer review is pending.

Add a replay clock, validation of fixture rights, identity and profile, and explicit replay provenance. The reader and rejection paths can be built on artificial traces pending an authorized recording.

Expected work in Replay reader, test sink, fixture manifest.

**Done when:** An authorized fixture yields identical decisions in repeated runs. Unknown association is rejected. Record the real-trace case as blocked until a permitted fixture exists. Record AT-SIM-002-01 at the evidence level reached.

### TASK-008 · Decode verified Pylontech telemetry

Implement only mapped fields for the exact unit. Consume the passive capability delivered by TASK-018 and qualified field comparisons. Approved replay may verify decoding before bench access. Handle invalid frames, disconnect and reconnect.

Expected work in Battery driver, passive transport interface, protocol map, reference fixtures.

**Done when:** Reviewer traces each supported field to source and resolution. Record replay and observed hardware results separately. A single physical reference comparison requires approved observation. Record AT-BAT-001-01, AT-BAT-001-02, AT-BAT-002-01 at the evidence level reached.

### TASK-009 · Record bounded events and expose protected export

Status: In review, merged into `main`. Local checks and hosted CI passed. Peer review and the limit values are pending.

Implement local event storage, paging, redaction and independently authorized bounded export. Obtain settings for retention and export access from the technical lead. Use configured test limits for automated checks.

Expected work in SQLite writer, event routes, snapshot API, access tests.

**Done when:** Reader and exporter capabilities are distinct. Logs and exports exclude seeded secrets. Exhausted storage reports degradation. Include sanitizer, bounds and denial evidence. Record AT-DIAG-001-02, AT-DIAG-002-01, AT-SEC-001-01 at the evidence level reached.

### TASK-010 · Show field quality and decision evidence on the dashboard

Status: In review, merged into `main`. Automated checks, hosted CI and a browser walkthrough passed. Screen reader, zoom, contrast and peer review are pending.

Build Overview, Batteries, Inverter and Events using the approved design. Include the export flow, keyboard navigation and last-reported state after lost API contact. Use a synthetic inverter until real profile evidence exists.

Expected work in Dashboard, API-contract fixtures, UI walkthroughs.

**Done when:** A reviewer locates the expired permission, distinguishes stale data from API loss and follows the decision into events. Record keyboard, viewport, denied-export and no-control checks. Record AT-DIAG-001-01, AT-UX-001-01 at the evidence level reached.

### TASK-011 · Prove revocation, restart and overload behavior

Status: In review, merged into `main`. Mock-harness tests and hosted CI passed. No bench operation is enabled. Peer review is pending.

Cover positive supervised sends, grant expiry/revocation and separately approved fault responses using spy backends as specified in F04. Exercise all four mode policies using doubles. Implement run-scoped local authorization handling for bench use in isolation. Inject expiry after encoding, full queues, logging failure, restart and an old grant. Do not enable bench operation.

Expected work in Output gate, local session policy, bounded queues, integration tests.

**Done when:** Sink evidence establishes rejected sends and revocation ordering. Reconnect and restart do not re-arm output. Diagnostic load cannot extend validity. Record AT-SAFE-002-01, AT-SAFE-003-01, AT-REL-001-01 at the evidence level reached.

### TASK-012 · Verify the S6 inverter profile in replay

Add only authorized mappings, request/response behavior, startup and loss policy supported by the selected profile. Compare results to the recorded reference. Keep the synthetic peer independent.

Expected work in S6 profile, replay scenarios, protocol map.

**Done when:** Covered exchanges meet documented expectations, with trace links and limits. Missing critical evidence blocks the S6 claim and live activation. Record AT-INV-001-02 at the evidence level reached.

### TASK-013 · Qualify the Pi and rehearse recovery

Prepare a reproducible Pi deployment and isolated restore. Measure load, queue delay, jitter, reconnects and resource use against approved bounds. Include a diagnostic load generator or completed dashboard. No physical transmission is required for isolated platform work. Include isolated transport submission on a test interface, interface binding, startup denial and an unarmed restore before a physical run.

Expected work in Deployment package, timing harness, restore report.

**Done when:** Capture measurements, artifact identity, recovery time and evidence age. Restored state cannot re-arm output. Unknown criteria stay blocked for physical qualification. Record AT-PERF-001-01, AT-REL-001-01 at the evidence level reached.

### TASK-014 · Assess one physical S6 pairing under supervision

Physical validation stays blocked until TASK-017 supplies a reviewed baseline for the exact pairing. Under qualified electrical review only, execute the separately approved exact-unit procedure after verified timing, isolation, fault policy and named session authorization. Schedule the optional endurance test separately if approved. Technical lead and electrical reviewer review the resulting evidence.

Expected work in Bench approval record, dated comparison and compatibility matrix.

**Done when:** Operator and reviewer record actual conditions, behavior and deviations against the approved baseline. Missing approval leaves the physical criterion blocked. Record AT-INV-002-01, AT-BAT-001-01 at the evidence level reached.

### TASK-015 · Publish the independent S7 assessment

Status: In review. The [assessment](s7-assessment.md) records S7 as unverified. S7 manuals and a human review are still needed.

Compare the exact S7 evidence with its own documented requirements. Record supported coverage, gaps or an unverified status. An S6 result never upgrades this row.

Expected work in S7 evidence record, compatibility matrix.

**Done when:** Review and record an independent disposition even if no S7 test can run. Record AT-INV-002-02 at the evidence level reached.

### TASK-016 · Release the demonstrated scope and evidence

Status: In review. The [handover](handover.md) and release build are prepared for a simulation-only scope. Peer review, the second-laptop offline reproduction and owner acceptance are pending.

Gather test results, package/config, BOM, approved mappings, diagnostic export, installation/troubleshooting notes, licenses, limitations and future work. Review actual results or blockers for 7, 8, 12, 13, 14, 17, 18 and 19.

Expected work in Release manifest, compatibility matrix, handover and acceptance record.

**Done when:** Reproduce the simulation from the release materials. Project owner can trace all six stakeholder acceptance anchors to results or explicit blockers and accept the demonstrated scope. Record AT-AUD-001-01, AT-OPS-001-01 at the evidence level reached.

### TASK-017 · Authorized baseline capture and verification

Obtain authorized traces of a working manufacturer-supported Pylontech/Solis pairing. Prefer existing approved evidence. Any new observation needs a separately approved procedure and qualified personnel. Record startup, normal exchange, operating limits, faults and communication loss/recovery with exact-unit metadata, attribution, rights and reviewer disposition in the [register](protocol-evidence-register.md). Done when AT-INV-002-03 passes for the target pairing. Missing coverage blocks TASK-014; R&D alone cannot close this gate.

### TASK-018 · Battery-side physical CAN adapter

Status: In review, merged into `main`. The adapter and battery send gate passed their mock-backend tests and hosted CI. No hardware CAN backend exists, so nothing has run on a real or virtual bus. Peer review is pending.

Implement configurable battery interface binding, RX-only monitoring, a separate default-disabled supervised TX capability, link health, bus-off invalidation and reconnect. Exercise profile-directed request, handshake and heartbeat proposals with a fake backend; actual manufacturer behavior remains unsupported until verified. Done when AT-BAT-002-02 and AT-BAT-003-01 demonstrate correct binding, capability separation and recovery without a device.

### TASK-019 · Inverter-side physical CAN adapter

Status: In review, merged into `main`. The adapter passed its mock-backend tests. No hardware CAN backend exists, so nothing has run on a real or virtual bus. Peer review is pending.

Implement independent inverter binding, inbound requests, bounded send through the shared gate and reporting for bus-off, uncertain submission and recovery. Reject aliased battery/inverter endpoints before opening. Done when AT-INV-001-04 passes on mock CAN with wrong-binding and stale/recovery cases, without hardware access.

## Acceptance-test ownership

Every row links one approved requirement to its acceptance criterion and test. The primary ticket owner records the result. Other listed tickets implement prerequisites or collect release/physical evidence. The original PRD remains authoritative for the test procedure.

| Requirement | Criterion | Acceptance test | Primary ticket | Supporting tickets |
| --- | --- | --- | --- | --- |
| NFR-AUD-001 | AC-AUD-001-01 | AT-AUD-001-01 | TASK-016 | TASK-005 |
| FR-BAT-001 | AC-BAT-001-01 | AT-BAT-001-01 | TASK-008 | TASK-014 |
| FR-BAT-001 | AC-BAT-001-02 | AT-BAT-001-02 | TASK-008 | — |
| FR-BAT-002 | AC-BAT-002-01 | AT-BAT-002-01 | TASK-008 | — |
| FR-DIAG-001 | AC-DIAG-001-01 | AT-DIAG-001-01 | TASK-010 | TASK-004 |
| FR-DIAG-001 | AC-DIAG-001-02 | AT-DIAG-001-02 | TASK-009 | — |
| FR-DIAG-002 | AC-DIAG-002-01 | AT-DIAG-002-01 | TASK-009 | — |
| FR-INV-001 | AC-INV-001-01 | AT-INV-001-01 | TASK-003 | — |
| FR-INV-001 | AC-INV-001-02 | AT-INV-001-02 | TASK-012 | — |
| FR-INV-002 | AC-INV-002-01 | AT-INV-002-01 | TASK-014 | — |
| FR-INV-002 | AC-INV-002-02 | AT-INV-002-02 | TASK-015 | — |
| NFR-OPS-001 | AC-OPS-001-01 | AT-OPS-001-01 | TASK-004 | TASK-016 |
| NFR-PERF-001 | AC-PERF-001-01 | AT-PERF-001-01 | TASK-013 | — |
| NFR-REL-001 | AC-REL-001-01 | AT-REL-001-01 | TASK-011 | TASK-013 |
| FR-SAFE-001 | AC-SAFE-001-01 | AT-SAFE-001-01 | TASK-003 | — |
| FR-SAFE-002 | AC-SAFE-002-01 | AT-SAFE-002-01 | TASK-011 | — |
| FR-SAFE-002 | AC-SAFE-002-02 | AT-SAFE-002-02 | TASK-003 | — |
| FR-SAFE-003 | AC-SAFE-003-01 | AT-SAFE-003-01 | TASK-011 | — |
| NFR-SEC-001 | AC-SEC-001-01 | AT-SEC-001-01 | TASK-009 | — |
| FR-SIM-001 | AC-SIM-001-01 | AT-SIM-001-01 | TASK-002 | — |
| FR-SIM-001 | AC-SIM-001-02 | AT-SIM-001-02 | TASK-001 | — |
| FR-SIM-002 | AC-SIM-002-01 | AT-SIM-002-01 | TASK-007 | — |
| FR-STATE-001 | AC-STATE-001-01 | AT-STATE-001-01 | TASK-002 | — |
| FR-STATE-001 | AC-STATE-001-02 | AT-STATE-001-02 | TASK-002 | — |
| FR-STATE-002 | AC-STATE-002-01 | AT-STATE-002-01 | TASK-006 | — |
| FR-STATE-002 | AC-STATE-002-02 | AT-STATE-002-02 | TASK-006 | — |
| NFR-UX-001 | AC-UX-001-01 | AT-UX-001-01 | TASK-010 | — |
| FR-SIM-003 | AC-SIM-003-01 | AT-SIM-003-01 | TASK-002 | — |
| FR-SIM-003 | AC-SIM-003-02 | AT-SIM-003-02 | TASK-002 | — |
| FR-INV-001 | AC-INV-001-03 | AT-INV-001-03 | TASK-003 | — |
| FR-STATE-002 | AC-STATE-002-03 | AT-STATE-002-03 | TASK-006 | — |
| FR-SAFE-002 | AC-SAFE-002-03 | AT-SAFE-002-03 | TASK-011 | — |
| FR-SAFE-002 | AC-SAFE-002-04 | AT-SAFE-002-04 | TASK-011 | — |
| FR-SAFE-003 | AC-SAFE-003-02 | AT-SAFE-003-02 | TASK-011 | — |
| FR-BAT-002 | AC-BAT-002-02 | AT-BAT-002-02 | TASK-018 | — |
| FR-BAT-003 | AC-BAT-003-01 | AT-BAT-003-01 | TASK-018 | — |
| FR-INV-002 | AC-INV-002-03 | AT-INV-002-03 | TASK-017 | — |
| FR-INV-001 | AC-INV-001-04 | AT-INV-001-04 | TASK-019 | — |

## Review, release and fallback

Use short-lived ticket branches and focused PRs. One owner integrates each shared contract. Registry and safety changes receive technical lead review. UI and protocol contributors can work against reviewed synthetic snapshots while separate evidence is collected. Run applicable CI on each merge and link the revision, fixture, environment and result to each AT. Exact commands are established at initialization under the approved rules.

At M0, run from a clean laptop environment and capture both positive and denied synthetic outputs. Before release, reproduce installation, exercise diagnostic and recovery failures, and check that previous authorization cannot survive a restart or isolated restore. For the Pi, review timing under load and compare it to verified profile limits. For physical work, the qualified reviewer approves the arrangement and recovery policy and the authorized operator records the run. A successful process start or transport submission alone cannot pass a physical criterion.

TASK-016 reconciles the stakeholder anchors: AC-01 with battery comparison and field validity, AC-02 with S6 replay/bench and the separate S7 assessment, AC-03 with fault and recovery tests, AC-04 with multi-device simulation and an explicit endurance disposition, AC-05 with diagnostics, and AC-06 with the handover package. The proposed 72-hour run needs its own supervised window, staffing and authorization. It is outside the base estimate.

If documentation, the Pi or bench approval is late, ship only the scope the owner accepts from observed evidence. Mark affected tests blocked with the missing prerequisite, remaining work and reviewer. Keep failed tests distinct from blocked or unexecuted tests. A simulation-only or read-only release does not close a physical acceptance test.

**Plan approval.** On 2026-12-21 the Smart Logics project owner approved the complete V1 plan, including delivery plan v0.2 and edge gateway budget v0.3, and closed planning. Confirm calendar dates, named staff, equipment inventory, landed prices and bench reservations at their respective delivery gates. Repository initialization and TASK-001 are the next steps when implementation is requested.
