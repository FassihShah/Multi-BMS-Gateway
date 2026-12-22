# Smart Logics gateway engineering rules

Project: Smart Logics Multi-BMS Communication Gateway  
Complexity: Advanced  
Status: In review  
Version: 0.2  
Owner: Smart Logics technical lead (engineering review)  
Last updated: 2026-12-22  
Based on: [Approved PRD v0.1 and feature specifications](PRD.md), [architecture v0.1](architecture.md), [operations v0.1](operations.md) and [dashboard design v0.1](design.md).

## Authority and scope

Apply these rules to the four-week prototype, beginning with the laptop simulation. The project owner approves product scope. The technical lead reviews architecture, security boundaries and release evidence. The qualified electrical reviewer owns approval of the physical setup, fault behavior and test procedure. Only an authorized bench operator may perform the approved physical test. Software review, a successful simulation and a replay result each establish only the claim they tested.

Work one authorized ticket at a time. Identify its FR or NFR, acceptance criteria and test IDs before changing code. If a ticket conflicts with an approved document, record the conflict and resolve it with the owner before changing the affected contract. Missing vendor evidence blocks the affected mapping or physical claim. Independent synthetic work can continue.

## Code and dependency conventions

- Keep one installable Python package and one communication worker. Use typed Python contracts with explicit units, nullability and source identity. Use Pydantic for input and configuration validation. Keep domain logic independent of FastAPI, SQLite and hardware drivers. The startup module alone selects and constructs mode-specific adapters.
- Follow Python naming conventions, use unit-bearing names such as `current_a` and distinguish receipt UTC from monotonic elapsed time. Use TypeScript for the dashboard, typed API fields and explicit quality variants. Centralize shared API contracts and approved UI tokens. Format Python with Ruff. Record the type checker, frontend scripts and pinned versions when the scaffold exists.
- Keep changes small enough to review through the normal entry point. Inject clocks, sources and sinks for tests. Keep synthetic, approved replay and machine-local fixtures separate. Avoid a second implementation of a safety decision in the UI, database or test harness.
- Use the approved stack when its feature enters scope. Keep hardware libraries optional in the laptop environment. Commit dependency manifests and reproducible locks for the supported targets. For a dependency change, review the source, license, advisories, platform support and lockfile diff. Escalate a major dependency or runtime change to the technical lead. Verify a clean install and the affected suite before promotion.

## Invariants and review evidence

| Invariant | Enforcement and reviewer check |
| --- | --- |
| M0 has no physical transmission capability. Simulation and replay cannot open physical devices. | Validate mode, source, profile and allowed sink before opening interfaces. Exercise the real startup path using an instrumented adapter factory. A rejected configuration must produce zero physical open and send calls. See AT-SIM-001-02 and AT-SAFE-002-01. |
| Freshness belongs to the field and the configured device. | The registry is the sole state writer. Bind updates to device, interface, profile and run. A voltage update cannot renew charge permission. Reject malformed or superseded inputs, preserve last-good evidence separately, and test true zero, explicit denial and unknown. See AT-STATE-001-01 and AT-STATE-001-02. |
| Every output must still be authorized at transport submission. | The communication worker serializes decision invalidation and send. Recheck time, run, source, mode, revision, profile, transport health and authorization generation at the last controllable point. Force expiry between encoding and submission with a deterministic clock. The sink must observe no submission of that candidate, and diagnostics must give the reason. See AT-SAFE-002-02. |
| A restart, reconnect or restore cannot grant authority. | Keep approvals for the current run, deadlines, permissions and pending output volatile. Invalidate the session on the transitions defined by the architecture. Require fresh evidence and an approved local recovery procedure. Test replay of an old grant after restart with a test sink. See AT-SAFE-003-01. |
| Device behavior requires device evidence. | Link each real mapping to an authorized source, exact unit/profile revision, covered fields and expected behavior. Leave unresolved fields unavailable. Maintain separate S6 and S7 evidence. A real profile must never fall back to a synthetic mapping. See AT-BAT-001-01, AT-INV-001-02 and AT-INV-002-02. |
| The dashboard and event store have read-only access to control state. | Publish coherent, immutable snapshots. Keep API, disk writes and export outside the communication worker. An API outage changes the display to last-reported values and unknown current decision. A stalled reader, full queue or failed write cannot prolong authority. See AT-DIAG-001-01, AT-DIAG-001-02 and AT-REL-001-01. |

For physical use, transport submission is the last software-controlled step. Previously submitted traffic can remain in driver or bus queues. Record measured delays and verify the device-specific failure policy before a physical claim. An uncertain submission must be reported as uncertain. Do not automatically retry it or invent a stop frame, fallback limit or safe silence.

Apply the send check to **both** physical endpoints, including timer-driven requests, handshake replies and heartbeats. Record endpoint, role, profile and direction in the authorization check. Missing [message evidence](protocol-evidence-register.md) blocks active exchange. CI uses a spy at each would-be physical backend to verify an allowed supervised submission, expiry/revocation after encoding, and a separately authorized fault response. Test denials by counting actual backend submissions (AT-SAFE-002-03, AT-SAFE-002-04, AT-SAFE-003-02). Never attach real hardware to these tests.

## Data, access and errors

- Treat frames, trace files, configuration and API input as untrusted. Validate bounds, mode and compatibility at entry. The transport assigns provenance. A payload or a replayed capture cannot declare itself a live source.
- Bind diagnostics locally by default. Enforce export authorization, range, field selection, row/byte ceilings and rate limits on the server. Keep credentials out of URLs, browser storage, logs, repository fixtures and exports. Ordinary diagnostic and export credentials grant no control authority. Test unauthorized access and redaction with recognizable dummy data.
- Keep the event database local, bounded and separate per environment. Use transactions for related writes and stable event IDs for duplicate suppression. Version migrations. Before deployment, verify backup integrity and restore into isolation with physical access disabled. For an incompatible rollback, recover the matching application, config and database together and preserve later evidence under its access rules.
- Use structured reason codes for invalid input, expired evidence, denied output, transport failures and unavailable storage. Record UTC, run/revision, mode, source, severity and relevant profile without raw restricted payloads. Track missed deadlines, queue depth, lost records and uncertain sends. Return a safe API error code and request ID. Keep user-facing error details consistent with the approved design.
- Bound queues, retries and diagnostic work. Record recovery attempts and evidence gaps. If event storage fails, expose the degraded state through an independent bounded counter. Apply the approved operating procedure when continued bench authorization depends on that evidence.

## Verification and CI

| Change under review | Required check for that change |
| --- | --- |
| Package, configuration or startup | Clean install for the supported target, configuration validation, normal entry-point smoke test and offline M0 run. CI uses synthetic inputs, isolated temporary storage and no physical interface or commissioning credential. |
| Decoder, registry, safety or transport | Unit and integration tests for ordinary, missing, invalid, duplicate, stale and out-of-order inputs. Include affected mode, send, revoke and restart cases. Use a fake clock and deterministic interleaving. A regression fix adds a reproducing test when existing tests would miss it. |
| API, events, export or dashboard | Contract and authorization tests plus affected UI walkthroughs. Check run/revision ordering, offline and reconnect behavior, keyboard focus, accessible text and independent charge/discharge decisions. Apply AT-DIAG-002-01, AT-UX-001-01 and AT-SEC-001-01 as relevant. |
| Platform, timing, storage or release artifact | Measure the affected Pi workload against approved limits, exercise failure and recovery, verify restore and record actual results against the artifact digest. Missing timing criteria block qualification. An authorized trace or virtual CAN result covers only its stated conditions. |

**Command status at this gate.** The checkout contains planning documents. No package scripts or CI jobs exist yet. At initialization, verify and document the exact clean-install, simulation launch, pytest, Ruff format/lint and Python type-check commands. Add frontend install, lint, type-check, build and UI test commands when the dashboard enters scope. Use the same verified entry points locally and in CI. The example commands in the project brief are scaffold targets.

**Evidence per check.** Record the AT ID, implementation path or manual procedure, tested revision, environment, fixture/profile revision, command or steps, actual result and evidence location. Classify each result as passed, failed, not run or blocked with a reason. Report coverage of changed critical decisions and their failure paths. A coverage percentage alone cannot establish that an expired permission was rejected at send.

## Git, reviews and agent permissions

Use short-lived branches from the mainline and a focused PR for each bounded change. Include the ticket ID, linked acceptance tests, verification results and remaining blockers. Require passing applicable checks before merge. Configure mainline protection when repository hosting and CI are initialized. The technical lead reviews changes to transmission, provenance, authorization, profile mappings and recovery. Record qualified electrical review separately for physical procedures and release claims.

| Actor or action | Authority |
| --- | --- |
| Engineer or AI working an approved implementation ticket | Inspect files, edit in-scope code and tests, run permitted hardware-independent checks and report evidence. Use simulation or approved replay when hardware is unavailable. |
| Change to scope, a public contract, dependency architecture, security policy or material data migration | Submit impact, alternatives and retest needs to the appropriate project owner or technical lead. Obtain approval before applying the change. Destructive data actions and deployment outside an isolated test environment require explicit authorization. |
| AI and automated jobs | No autonomous physical transmission, live tests, inverter setting changes or interlock bypass. Never invent vendor definitions, approvals or passing results. Keep secrets and proprietary captures outside shared artifacts. |

## Change records and completion

Update the owning document first. Product or acceptance changes belong in the PRD or feature spec. Changes to state ownership, interfaces or authorization belong in architecture and its decision record. Deployment, release and restore changes belong in operations. User-visible behavior belongs in design. Update these rules if an engineering gate changes, and propagate approved changes to phases, ticket dependencies and acceptance coverage. Keep stable IDs. Record implementation progress in execution memory only after implementation begins, with links to actual evidence.

A ticket is complete when its agreed behavior works through the normal entry point, its required positive and negative checks pass, its diff and security impact have been reviewed, and required documentation and approvals are recorded. A required check that is blocked or unexecuted leaves its acceptance claim open. The owner may accept a narrower handover with explicit limitations. The release record must identify which results are simulated, replayed, passively observed or supervised.

**Rules approval.** On 2026-12-21 the Smart Logics project owner approved engineering rules v0.1 and authorized planning the delivery phases, tickets and deployment cost model.
