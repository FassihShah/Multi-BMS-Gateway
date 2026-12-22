# Smart Logics Multi-BMS Gateway V1 architecture

Project: Smart Logics Multi-BMS Communication Gateway  
Complexity: Advanced  
Status: In review  
Version: 0.2  
Owner: Smart Logics technical lead (proposed architecture owner)  
Last updated: 2026-12-22  
Based on: [Approved V1 PRD v0.1 and F01–F06](PRD.md). Companion: [Deployment, release and recovery](operations.md).

## What runs, and why

One gateway instance owns one operating mode and one communication worker. Start with a laptop, two synthetic batteries and an in-process inverter peer. Use the same normalization, safety and output-policy code for replay and later verified profiles. Device access is selected once at startup. M0 ships with no physical transport available. A later physical configuration must meet the separate commissioning gates.

The decision that matters most is **who can send**. Only the mode-specific transport can accept a send, and only after checking the decision against current evidence. The dashboard can read an immutable copy. A stalled browser, a slow export or a database lock must never extend a charge permission.

```mermaid
flowchart TD
    source["Source selected for this run: synthetic, trace, or approved CAN A"] --> decoder["Battery profile decoder"]
    decoder --> reg["Per-device registry and field quality"]
    reg --> state["M0 sim-A, Week 2 synthetic aggregate, or one physical battery"]
    state --> safety["Safety decision"]
    peer["Selected inverter peer or verified CAN B input"] --> profile["Virtual BMS profile"]
    safety --> profile
    profile --> gate["Transport send boundary: recheck current authority"]
    decoder -.->|Profile-declared battery action| gate
    gate -.->|Verified supervised exchange only| batterySink["Bound CAN A send capability"]
    gate --> sink["Mode-bound test sink or authorized CAN B"]
    reg --> snap["Immutable diagnostic snapshot"]
    safety --> snap
    gate --> snap
    snap --> api["Local read-only API and dashboard"]
    snap --> writer["Bounded diagnostic event queue"]
    writer --> db["Local SQLite event history"]
    db --> api
```

The diagram shows alternative transports. Live monitoring has no inverter sink. In a supervised configuration the physical buses are independent, and raw battery frames cannot flow into the inverter transport. Replay of previously captured physical data always carries **replay** provenance.

## Runtime and code ownership

| Responsibility | Owner and contract | Approved requirements |
| --- | --- | --- |
| Startup and transport lifecycle | Validate one mode and a compatible set of sources, sinks and profiles before opening anything. Provide separate receive and send capabilities. Only the composition root builds adapters. | FR-SIM-001, FR-SAFE-002 |
| Battery sources and decoders | Synthetic generator or replay reader supplies labeled frames. Independent A/B synthetic drivers and the verified battery driver emit the same typed updates. A battery profile may propose a documented request, handshake or heartbeat. Only the transport gate may submit it. RS-485 remains optional pending documentation. | FR-SIM-002, FR-SIM-003, FR-BAT-001, FR-BAT-002, FR-BAT-003 |
| Normalization and registry | Sole writer of per-device state. Bind identity to configured interface, device and profile. Derive quality per field and expose coherent revisions. | FR-STATE-001 |
| Composition | Select the validated single physical device or compute declared synthetic metrics. Return unavailable when required inputs are missing. Keep individual sources visible. | FR-STATE-002 |
| Safety evaluator | Evaluate a coherent revision against the profile’s critical fields, independent native permissions and limits, faults, mode, provenance and current link state. Return a reasoned decision. | FR-SAFE-001 |
| Inverter profile and send boundary | Profile handles supported requests, timing and encoding. Gate alone can submit output. Reject mismatched or expired proposals. Recovery requires fresh evidence and fresh authorization. S7 has its own evidence entry. | FR-INV-001, FR-INV-002, FR-SAFE-002, FR-SAFE-003 |
| Diagnostics | Publish immutable snapshots and bounded structured events. API reads snapshots and event history. Dashboard polls versioned read routes. Export has a separate access check. | FR-DIAG-001, FR-DIAG-002 |

**Proposed stack.** Use an installable Python 3.11+ package, Pydantic at input and configuration boundaries, pytest with injectable clocks, and FastAPI/Uvicorn with one application worker. Serve the compiled React/TypeScript/Vite dashboard locally from the same origin. SQLite suits bounded local events and needs no network service. Validate the exact Python, package and OS versions in CI and on the intended Pi before pinning a release. A Linux-only adapter using python-can/SocketCAN can be added after M0. A serial dependency is justified only for a documented diagnostic profile.

**Repository map.** The current checkout contains the project brief, planning documents and feature specifications. The paths below are proposed implementation boundaries. A single package keeps the synthetic path portable and lets hardware dependencies remain optional.

| Proposed location | What belongs there |
| --- | --- |
| `src/multi_bms_gateway/main.py` and `settings.py` | Startup, validated configuration, mode-specific dependency construction and shutdown |
| `interfaces/`, `drivers/`, `simulator/` inside the package | Receive/send capabilities, battery and inverter profiles, synthetic peers, replay and clocks |
| `core/`, `safety/` inside the package | Typed contracts, state ownership, aggregation, decisions and send policy |
| `diagnostics/`, `api/` inside the package | Read models, event store, authorization and local API |
| `dashboard/`, `config/`, `tests/`, `deploy/` at repository root | UI, versioned nonsecret settings, tests/fixtures and later Pi service definitions |

### Interface binding and profile selection

Bind each transport instance to a configured interface identity, bus role, capabilities and permitted profiles. Resolve driver registration at startup. Frame routing uses the interface plus any verified device address and profile rules. Reject ambiguous identity or aliases that resolve both V1 roles to the same physical bus. Extra independent transport instances and documented, distinguishable addresses can be represented by the same contract for V2. The proposed two-channel board already dedicates A to one battery and B to one inverter. Another independent bus needs additional interfaces; sharing a bus would need proven addressing and approved topology. V1 rejects additional physical battery sources.

Both directions of any battery dialogue are defined in the [evidence register](protocol-evidence-register.md). Pending requests, expected replies and timeouts belong to the profile bound to that interface and run. No receive callback, timer or driver can send directly. At submission the shared gate checks the endpoint, direction, message role, profile revision, current session, evidence and deadline. A battery-side grant does not authorize inverter TX or vice versa. Passive monitoring has no TX capability on either side. Bus-off or uncertain delivery invalidates affected proposals and records health; reopening requires new evidence and fresh authorization. The [synthetic aggregation policy](specs/F03-device-state.md) applies only in its explicit Week 2 scenario.

## State, ordering and timing

| Internal type | Key fields | Ownership and lifetime |
| --- | --- | --- |
| Received frame | Run ID, configured source/interface, mode, receipt UTC and monotonic time, profile ID, payload and optional source sequence | Transport stamps the envelope. Payload data cannot declare trusted mode or source. Discard raw data after decode unless an authorized capture procedure applies. |
| Field update | Device and profile, value/unit, validation outcome, field receipt time and available ordering evidence | Decoder emits only mapped fields. Registry rejects invalid, superseded or incorrectly bound updates. Rejection evidence is separate from last good value. |
| Device and aggregate snapshots | Run ID, revision, individual field values and quality, health, source membership, aggregate assumptions | Registry publishes one immutable revision. Missing, invalid, unsupported and stale differ from zero, false and a verified empty fault list. Synthetic and individual namespaces stay distinct. |
| Safety decision and output proposal | Mode, run ID, source set, decision revision, profile revision, permitted directions and limits, reasons, earliest critical expiry, authorization generation | Volatile. Profile can encode only the permitted decision. A stricter native update, critical invalidity, health loss or authorization change invalidates affected proposals. |
| Diagnostic event | Event ID, UTC, run/revision, device/profile, mode, severity, reason, redacted details | SQLite writer alone persists events. Stable IDs allow duplicate insert suppression. Events are evidence, never input to control. |

Monotonic time drives scheduling, field expiry and the send check. At the expiry instant the field is stale. UTC serves people and logs. Replay advances a run-local clock using recorded intervals. A duplicate with known ordering cannot extend freshness. Some profiles repeat identical values legitimately. Where sequence information is absent, use documented cadence and identity rules, record ordering limitations, and block a critical use that cannot establish freshness. Malformed frames do not overwrite the last good sample. If their arrival makes current evidence suspect under the profile, mark the affected quality and withhold authorization even while showing that last sample for diagnosis.

### A permission expires after encoding

1. The communication worker receives a permitted synthetic snapshot and encodes a candidate reply. Before handing it to the sink, a voltage update arrives and the charge permission reaches its expiry.
2. The same worker serializes state mutation, deadline evaluation, revocation and submission. It processes pending invalidations, reads the monotonic clock at submission, and compares the candidate’s run, source, mode, revision, profile, authorization generation and deadline with current state.
3. A mismatch discards the candidate. The worker records the reason and may evaluate a new decision. The transport never queues stale candidates for retry. The diagnostic reader can now show fresh voltage alongside stale permission.
4. A successful submit means only that the selected transport accepted the frame. Driver, kernel and bus queues can outlive that check. For a physical profile, reviewers must bound that delay, account for already-submitted traffic and approve loss/recovery behavior before enabling transmission. A verified baseline from TASK-017 is also required before physical virtual BMS validation.

Use a dedicated communication thread with a single state writer and a bounded, nonblocking transport submission. Process capped receive batches so continuous input cannot starve deadlines. Treat an overrun, critical input backlog beyond its budget, or indeterminate transport outcome as a fault affecting output eligibility. Never drain an unknown backlog and immediately declare ready. Scheduling budgets and permitted physical queue behavior depend on exact profile evidence. The API thread reads a published pointer to an immutable snapshot. Snapshot publication uses a short synchronization boundary. A separate writer handles SQLite I/O. Size limits apply also to diagnostic queues, export work and payloads. Release measurements must cover contention within the shared process.

## Mode and authorization contracts

| Mode | Available capabilities | Startup and recovery |
| --- | --- | --- |
| Simulation | Synthetic input and synthetic peer only | Default. Reject a physical destination before resolving or opening an adapter. |
| Replay | Authorized file input and test sink only | Verify fixture identity, profile and provenance. Reject unknown mapping. |
| Live monitoring | Approved passive battery receive path only | Require exact unit binding and approved observation setup. A reconnect begins with fresh acquisition. |
| Supervised live | One verified battery interface and one matched inverter interface, with independent RX/TX capabilities | Disabled by default. Require approved profile, failure behavior, bench authorization and current safety decision. |

For the proposed supervised launch, a protected local commissioning record identifies the operator, approved test, exact units/interfaces, configuration and profile digests, permitted actions and validity window. A local operator must activate that record for **this process run** through an OS-restricted local channel. The technical lead and electrical reviewer define who may issue and activate it before any bench deployment. Validate the record against locally protected approval material. The operator channel can revoke authority, cannot manufacture profile evidence, and is absent from M0, replay and monitoring. Dashboard and export credentials confer no commissioning rights. Fault, authorization expiry, operator revocation, mode change or restart invalidates the session and pending proposals. An approved recovery procedure is required to open a fresh session. A stored record or a service restart cannot re-arm the gateway.

The approved equipment-specific failure policy must distinguish normal output, fault response, bus loss and uncertain submission. Do not guess a safe stop message, a default limit or the safety of silence. If the verified policy requires a fault response, it needs its own explicit authorization conditions and tested path. If the runtime or transport cannot perform the approved behavior under the specified failure, the physical profile stays blocked.

## API, security and operational contracts

| Read surface | Response and checks |
| --- | --- |
| `GET /health`, `GET /api/v1/gateway` | Separate process health from communication health and safety readiness. Include mode, interface status, snapshot age, policy state and last reason. |
| `GET /api/v1/batteries`, `GET /api/v1/batteries/{device_id}` | Return coherent snapshots with per-field value, unit, quality, source and update time. Include run and revision. An unknown device returns 404. |
| `GET /api/v1/aggregate`, `GET /api/v1/inverter` | Identify synthetic aggregation or single-device state, profile status, inbound metadata and observed output status. |
| `GET /api/v1/events`, `GET /api/v1/events/export` | Use an opaque cursor tied to a stable event range, bounded pages and retention. Export requires an explicit export credential, allowable fields, time range and byte/row ceiling. Reject excess requests before processing. |

For example, a field can be represented as `{"value":false,"quality":"valid","source_mode":"simulation","unit":null}`. A missing permission has `value:null` and `quality:"missing"`. Each snapshot also identifies the device, profile, run, revision, receipt time and field age. The display recomputes age between polls and marks loss of API contact. Keep GETs free of control side effects. Disable caching of current health/telemetry and protected exports. Bound concurrent reads. Return an error code and request ID for invalid parameters (422), missing or insufficient export credentials (401/403), rate limiting (429) and unavailable storage (503). An expired pagination cursor requires restarting the query. Version breaking public contracts explicitly, and record schema/profile revisions with fixtures and evidence.

| Trust boundary or threat | Proposed control and residual limit |
| --- | --- |
| CAN frame, trace or configuration falsely claims identity | Bind source to trusted transport and protected config. Validate schema, profile, length, range and ordering. CAN payload validation alone cannot authenticate the transmitting hardware. Bench isolation and exact device binding need independent review. |
| Synthetic data or a remote user attempts physical output | Mode-specific constructors, isolated interfaces and an independent send check. No HTTP mode or control route. Hold a single-instance lock for any physical deployment. |
| Browser or local process reads restricted evidence | Bind loopback, validate Host and Origin as appropriate, serve same origin, disable permissive CORS. Default local readers see sanitized diagnostics. Use a separately provisioned, revocable export credential checked server-side; keep secrets out of URLs, logs and persistent browser storage. LAN access is a separate reviewed configuration. |
| Tampered profiles, secrets or raw captures | Restrict configuration, credentials and approval material by OS ownership. Keep proprietary evidence in access-controlled local storage, with identifiers in the repository. No cloud or tenant boundary is required for this single-site prototype. |
| Compromised process or diagnostic overload | Least-privilege OS identity, limited device access, bounded work and independent native protections. In-process modules share OS privileges. A hostile local workload or a requirement for isolation from a compromised API would reopen the single-process decision before physical use. |

## Design decisions and review evidence

| Proposed decision | Reason and qualification |
| --- | --- |
| ADR-001 · One modular process with a dedicated communication worker | Keeps M0 reproducible and gives state a single writer. Multiple web workers would create competing device owners. Measure worst observed delay on the Pi. Revisit isolation if timing or trust requirements fail. |
| ADR-002 · Select capabilities at startup and revalidate at submission | A mode label or a valid decision at encode time cannot cover expiry, backlog or revocation before send. The transport boundary owns the final check. |
| ADR-003 · Volatile control state, bounded durable evidence | SQLite supports offline engineering review. Restoring a database cannot restore authority. Independent evidence copies and migration policy appear in the operations companion. |
| ADR-004 · Version profiles by exact configuration and evidence | Reuse the adapter contract across manufacturers and the synthetic peer. S6 and S7 maintain separate mappings, decisions and compatibility claims. |

Unit tests exercise decoders, ordering, expiry, decision branches and aggregation using a fake clock. Integration tests run the normal entry point with two synthetic sources and an instrumented sink, force the send interleaving above, revoke authorization, and inject queue, disk and transport failures. API/UI tests verify read-only behavior, authorization, quality text and keyboard access. Approved traces test only covered frames and timings. Linux virtual CAN can test multiple processes without equipment. The target Pi and supervised bench gates require independent evidence.

| Review focus | Traceable acceptance tests |
| --- | --- |
| Source isolation, replay, ordering and aggregation | AT-SIM-001-02, AT-SIM-002-01, AT-BAT-001-02, AT-STATE-001-01, AT-STATE-002-02 |
| Native limits, send race, recovery and distinct inverter profiles | AT-SAFE-001-01, AT-SAFE-002-02, AT-SAFE-003-01, AT-INV-001-02, AT-INV-002-02 |
| Operator visibility, secure export, load and offline use | AT-DIAG-001-01, AT-DIAG-002-01, AT-REL-001-01, AT-SEC-001-01, AT-PERF-001-01, AT-OPS-001-01, AT-AUD-001-01, AT-UX-001-01 |

**Architecture approval.** On 2026-12-17 the Smart Logics project owner approved architecture v0.1 and its operations companion and authorized the design stage. Hardware-specific limits, verified wire behavior, evidence retention, named commissioning authorities and measured Pi performance remain open for their respective gates. Runtime tests and bench procedures have not been executed.
