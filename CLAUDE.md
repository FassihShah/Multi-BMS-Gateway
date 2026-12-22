# Multi-BMS Communication Gateway

**Organization:** Smart Logics  
**Repository:** `multi-bms-gateway` (private)  
**Project stage:** V1 engineering prototype  
**Timebox:** Four weeks  
**Context date:** 17 December 2026  
**Audience:** Claude Code, software engineers, technical lead and electrical reviewer

## 1. Read this first

You are building an edge communication gateway for battery management systems (BMS) and solar/hybrid inverters. This is an embedded/IoT integration project with a local diagnostic dashboard, not primarily a monitoring app.

The long-term objective is to enable **electrically validated batteries from different manufacturers to operate with a single inverter** by translating their different BMS communication protocols into a coordinated inverter-facing battery interface.

The initial version is deliberately narrower. It establishes the software and communication foundation using one physical Pylontech battery and a Solis low-voltage hybrid inverter, with multiple batteries represented in software simulation. It must be possible to start development without owning or connecting the physical hardware.

Communication interoperability does not prove electrical compatibility. A gateway cannot make inherently incompatible battery packs safe to connect. Native BMS protections must remain active. Do not treat this prototype as a certified controller, production-safe installation or universal battery compatibility solution.

### Instructions for the coding agent

- Inspect the existing repository, dependencies and Git status before editing. If it is empty, initialize it using the structure in Section 8.
- Build working, testable software in small vertical slices. Do not only produce architectural documentation.
- Begin with the first simulation milestone defined in Section 14. Do not start with the dashboard or live hardware integration.
- Use the architecture and scope in this document unless the project owner approves a change.
- Do not invent manufacturer CAN identifiers, payloads, register maps, scale factors, timing requirements, pinouts, limits, alarms or handshake behavior. Unknowns must be explicitly marked unverified.
- Synthetic protocol fixtures must use a clearly separate test profile, not be labelled as actual Pylontech or Solis messages.
- Do not enable physical transmission, modify inverter settings, bypass an interlock, connect power equipment or run live tests autonomously.
- Run relevant automated tests and lint/type checks for every feature. Report actual results, known limitations and remaining work.
- Keep implementations simple. Prefer a modular monolith over microservices or unnecessary cloud infrastructure.
- Keep credentials and proprietary protocol data out of public repositories, sample configurations and logs. Check licenses before reusing external code.
- When blocked by missing hardware or undocumented protocol details, keep building and testing hardware-independent components. Record the blocker rather than making assumptions.
- Update `docs/decisions.md` and `docs/progress.md` for consequential decisions, verified findings, test evidence and blockers. Do not mark work complete based on code generation alone.

## 2. Problem and product vision

### The current problem

Different battery manufacturers implement different BMS messages and operating behavior, even when using the same physical communication interface such as CAN or RS-485. Inverters expect specific communication profiles, message formats, reporting intervals, charge/discharge limits, fault information and startup behavior.

An inverter may support two battery models individually without supporting their simultaneous operation. Separate communication links alone do not solve conflicting battery information or electrical compatibility.

### The proposed product

A physical edge device sits at the communication boundary between the batteries and inverter. It receives information from each supported battery using a manufacturer-specific adapter, normalizes that data into a common internal representation and validates it through a safety state engine.

A virtual BMS presents the appropriate battery communication profile to a supported inverter. It is not a replacement for the real BMS. The gateway also exposes read-only diagnostic snapshots for local monitoring, engineering tests and troubleshooting.

### Why this is useful

- One consistent interface to different supported battery protocols.
- Reusable integration drivers instead of redesigning the entire gateway for each manufacturer.
- Centralized visibility of battery telemetry, communications and faults.
- A controlled path toward qualified multi-battery interoperability.
- Local operation without depending on cloud connectivity.

## 3. V1 scope and target equipment

| Item | V1 decision | Status / qualification |
| --- | --- | --- |
| Battery manufacturer | Pylontech | Confirmed target |
| Reference battery | US5000, 48 V nominal, 4.8 kWh, LiFePO4 | Development reference only. Confirm exact test model, firmware and manufacturer documentation. |
| Primary inverter | Solis S6 low-voltage hybrid family, reference S6-EH1P(3–10)K-L-PLUS | Exact SKU, firmware and supported battery profile require verification. |
| Secondary inverter | Solis S7 low-voltage hybrid family, reference S7-EH1P(3–6)K02-NV-YD-L | Independently assess compatibility. Do not assume compatibility with S6 code. |
| Physical equipment access | Battery and inverter access | Stakeholder confirmed availability. Exact units have not been recorded. |
| Primary interface | CAN | Verify per-device profile, wiring, data format and timing. |
| Optional diagnostics | RS-485 | Only for documented, approved diagnostic access. RS-485 does not automatically mean Modbus. |
| Edge hardware | Raspberry Pi 4B with two independent, isolated CAN interfaces | Proposed prototype hardware, not certified production hardware. |
| Physical battery count | One | No live multi-battery or mixed-brand installation in V1. |
| Simulated battery count | At least two independent devices | Demonstrate extensibility and aggregation in simulation only. |
| UI | Local engineering diagnostics | Read-only, not a consumer app or commercial cloud service. |

The consultant indicated S6 and S7 support the same communication protocol. This is a stakeholder statement, not verified evidence of identical message mappings, startup requirements, firmware behavior or regional compatibility. The exact model and firmware do not need to be requested again to begin simulation, but must be resolved before implementing or activating a physical device profile.

### V1 must deliver

1. Independent communication adapters and a reusable transport abstraction.
2. Pylontech-specific driver structure, verified decoding for available documented messages and communication health monitoring.
3. A normalized battery data model and device registry.
4. Multi-battery simulation, aggregation logic and extension points for additional manufacturers.
5. A mandatory safety engine validating the data and decisions that reach the inverter-facing interface.
6. A virtual BMS implementation for the verified Solis S6 battery profile, initially tested only in simulation and replay. Separate S7 assessment.
7. Local read-only API, engineering dashboard, event logging and authorized diagnostic export.
8. Reproducible installation, software tests, protocol mapping, compatibility matrix, hardware bill of materials and handover evidence.

### Explicitly out of scope

- Live operation of multiple independent physical batteries or different battery manufacturers together.
- Arbitrary parallel battery connections and high-voltage battery systems.
- Designing new power electronics, power converters, custom PCBs or a certified safety controller.
- Bypassing manufacturer protections or overriding BMS/inverter limits.
- Commercial hardware production, regulatory certification or production installation.
- Mobile applications, cloud SaaS, fleet management, billing, remote control and AI-based energy optimization.
- Implementing every industrial or automotive protocol.

If a model's protocol is inaccessible or the safety review blocks live integration, V1 may finish as a read-only acquisition and simulation proof of concept with documented blockers. This is preferable to an unverified live integration.

## 4. System architecture

### Logical architecture

```mermaid
flowchart LR
    B["One physical Pylontech BMS"] <-->|"Independent CAN A<br/>Approved access only"| A["Battery transport + Pylontech driver"]
    S["Multiple simulated batteries"] --> SIM["Simulator / replay transport"]
    A --> N["Normalized device state + registry"]
    SIM --> N
    N --> G["Aggregation / state composition"]
    G --> SAFE["Mandatory safety state engine"]
    SAFE --> V["Virtual BMS / verified inverter profile"]
    V <-->|"Independent CAN B<br/>Live TX gated"| I["Solis inverter"]
    IT["Simulated inverter peer"] <-->|"Simulation only"| V
    N --> D["Read-only diagnostic snapshots"]
    SAFE --> D
    V --> D
    D --> API["Local FastAPI service"]
    API --> UI["Engineering dashboard"]
    D --> DB["Bounded SQLite event store"]
```

This is a **communication architecture, not a power wiring diagram**. The live and simulated inverter paths are mutually exclusive at runtime. Simulated inputs must never be allowed to influence a live inverter-facing output. The diagram shows alternative modes, not all connections active simultaneously.

### Component responsibilities

| Layer | Responsibility |
| --- | --- |
| Interfaces / transports | Receive, and where explicitly permitted transmit, frames. Manage connection lifecycle, timestamps and interface health. No manufacturer-specific business rules. |
| Battery drivers | Decode documented manufacturer messages, validate input and produce typed updates with source identity and provenance. |
| Device registry | Manage configured devices and independent per-device state. Do not merge identities on a global CAN ID alone. |
| Normalization | Convert verified units, sign conventions, enumerations and faults into the common model. Preserve raw diagnostic evidence separately. |
| Aggregation | Produce a distinct logical state from simulated devices. In V1 physical single-battery operation, preserve the validated individual battery's information. |
| Safety engine | Evaluate current evidence, permissions, operating limits, data quality and fault states. Produce an explicit safety decision with reasons. |
| Virtual BMS | Handle the verified inverter-facing battery communication contract, including incoming messages when required. Encode only authorized, validated state. |
| Transport output policy | Enforce physical transmission restrictions at the actual send boundary, independently of the API and UI. |
| Diagnostics | Provide immutable or copied snapshots of device state, gateway health, protocol status and errors. |
| API / dashboard | Read-only access to the diagnostics layer. They are not part of the real-time communication loop. |
| Simulator / replay | Supply deterministic synthetic scenarios and authorized recorded traces to test the complete pipeline with no physical equipment. |

CAN A and CAN B must remain independent communication buses in the prototype. Do not simply bridge raw frames between them. Each bus may require a different verified profile and configuration. The virtual BMS is a protocol adapter with safety validation, not a transparent router.

## 5. Communication standards and integration approach

| Interface / protocol | Meaning and relevance | V1 |
| --- | --- | --- |
| CAN bus | Multi-node frame-based communication bus widely used for device communication. Applications define payload meaning, message timing and operating behavior. | Primary interface. |
| RS-485 | Differential serial electrical interface that can support multidrop communication. It does not specify the application protocol. | Optional documented diagnostics. |
| RS-232 | Point-to-point serial electrical interface. | Not required. |
| Modbus RTU | Register-oriented protocol often carried over RS-485. Requires a correct register map and permitted access method. | Only if the selected equipment explicitly requires it. |
| Modbus TCP | Modbus application messages transported over TCP/IP. | Only if specifically required. |
| Ethernet | Network communication technology used for local IP services. | Local diagnostic network optional. Not the primary BMS protocol. |
| BMS-A / BMS-B | Potential manufacturer-specific connector or channel labels, not assumed to be standardized protocols. | Interpret only using device-specific documentation. |
| CANopen / SAE J1939 | Higher-level protocol families built on CAN. The presence of CAN does not establish support for these protocols. | Not assumed or implemented. |
| PROFINET, PROFIBUS, DNP3, DH+ | Industrial/utility communication protocol families. Modicon is a PLC family historically associated with Modbus. | Outside V1. |

Manufacturer-specific information is handled using versioned device profiles. Each profile must record:

- Manufacturer, exact model/SKU, firmware, region and profile identifier.
- Supported roles and verified interface configuration.
- Authorized source material, documentation revision and confidence/evidence status.
- Message identifiers and frame type, direction, payload length, byte order, scaling, units, signedness and validity rules where documented.
- Required messages, reporting cadence, handshake or request/response behavior, fault semantics and communication-loss behavior.
- Evidence linking each verified mapping to a specification or authorized test fixture.
- Known unsupported messages, assumptions, limitations and unresolved questions.

Do not place invented values in a real manufacturer's profile. Until evidence exists, real protocol functions may explicitly raise an unsupported-profile error or return unknown values. Do not silently fall back to a synthetic profile.

## 6. Normalized battery data contract

Use Pydantic models with explicit validation and Python type hints. Keep transport frames, decoded updates, normalized device state, aggregate state and inverter-facing safety decisions as separate types. A normalized snapshot is not itself an inverter command.

The following is a proposed internal schema, not any manufacturer's wire format. Values are nullable when not supported or not yet acquired. Exact names can evolve during initial implementation while preserving the contract.

| Field | Type / unit | Purpose |
| --- | --- | --- |
| device_id | string | Stable unique configured device identity |
| manufacturer, model, firmware | string or null | Device metadata, never guessed |
| profile_id | string | Versioned decoding profile |
| source_mode | enum | simulation, replay, live_monitoring or supervised_live |
| voltage_v | float or null, volts | Documented pack voltage |
| current_a | float or null, amperes | Internal sign convention: positive charging, negative discharging. Verify source convention. |
| temperature_c | float or null, Celsius | Documented temperature reading with sensor/measurement type |
| min_temperature_c, max_temperature_c | float or null | Documented temperature range if available |
| soc_pct, soh_pct | float or null, percent | State of charge and state of health |
| charge_current_limit_a | float or null, amperes | Explicit documented charge limit magnitude |
| discharge_current_limit_a | float or null, amperes | Explicit documented discharge limit magnitude |
| charge_voltage_limit_v | float or null, volts | Documented limit, if available |
| discharge_voltage_limit_v | float or null, volts | Documented limit, if available |
| charge_allowed, discharge_allowed | bool or null | Native permissions. Null means unknown, not allowed by default. |
| operating_status | enum or null | Documented battery state |
| faults | list or null | Canonical fault category, native code, severity, origin and timestamp. Unknown remains unknown. |
| received_at | UTC timestamp | Diagnostic receipt time |
| last_seen_monotonic | internal monotonic clock value | Local freshness evaluation, not a wall-clock timestamp |
| field_quality | map | Per-field status, origin and last update time |
| health | enum | Initializing, healthy, degraded, stale, disconnected or faulted |

Maintain field-level freshness. A newly received voltage frame must not make an old current-limit or permission value fresh. Missing values must never be presented as zero, normal, fault-free or permission-granted. Distinguish a verified empty active-fault list from unavailable fault information. A real zero measurement or explicit false permission is different from null.

Use wall-clock UTC for logs and monotonic elapsed time for data expiration. Reject corrupted, malformed, unsupported or implausible input using verified rules. Record discarded frame reasons and never update trusted state with invalid values. Prevent stale or superseded updates from overwriting newer state where ordering evidence is available.

### Aggregation assumptions

- A single physical battery is the only physical source in the V1 operating path.
- Simulated multi-device aggregation demonstrates that the architecture can track multiple independent devices.
- Preserve each device's individual data and quality. Expose aggregate values in a separate namespace.
- A synthetic aggregate may demonstrate mathematically meaningful simulated metrics using documented assumptions, such as capacity-weighted SoC when capacities are known. Missing inputs should produce an unavailable value where the metric cannot be defined reliably.
- Never infer real usable capacity, pack voltage, permissible current or live charge/discharge limits by simply adding or averaging values across unrelated battery systems.
- No live multi-device aggregation policy is authorized in V1. Any future physical composition policy requires a verified topology, manufacturer constraints, electrical and fault analysis and separate approval.

## 7. Safety, operating modes and failure policy

This section is a set of mandatory software guardrails, not a complete electrical safety case. Real hardware work requires a qualified power electronics engineer and a manufacturer-supported test arrangement. Software-only safeguards are insufficient.

### Operating modes

| Mode | Input | Inverter-facing output | Default? |
| --- | --- | --- | --- |
| simulation | Synthetic battery data and simulator transport | Synthetic inverter peer only | Yes |
| replay | Authorized recorded test traces | Test sink only | No |
| live_monitoring | Approved physical passive/read-only acquisition | No physical inverter TX | No |
| supervised_live | One verified physical battery and approved verified inverter profile | Potential physical TX, subject to all gates and approved bench test procedure | Disabled by default |

Modes must be explicit and mutually exclusive. A simulated, replay or unknown-provenance value must not reach a physical transmit path. Real profile configuration must identify the physical device and interface, not implicitly use defaults.

Do not make mode selection, hardware configuration or physical TX authorization remotely accessible through the dashboard or public API. Process restart must not automatically resume physical TX. The safety approval workflow is an engineering and hardware responsibility, not something Claude can self-certify.

### Safety engine

Model the safety engine as a deterministic, testable function/state machine. Suggested conceptual states:

- `INITIALIZING`: insufficient verified evidence or startup incomplete.
- `OBSERVING`: monitoring/replay/simulation path active, without physical output authorization.
- `READY`: required data and protocol profile are verified for the current mode.
- `DEGRADED`: incomplete or suspect state affecting confidence.
- `FAULTED`: native fault, stale critical data, transport failure or policy violation.
- `BLOCKED`: missing authorization, incorrect mode/profile or unresolved failure behavior.

Keep operating mode and safety state separate. State names do not imply hardware certification. State transitions must be explicit and logged. Readiness alone does not enable physical output.

At a minimum evaluate device identity, profile verification, freshness of all critical fields, native charge/discharge permissions and limits, native faults, transport health, coherent input snapshot, mode/provenance and operator authorization for any supervised test.

A native prohibition or fault cannot be overridden by the virtual BMS. Unknown permissions or missing limits are not permission to charge or discharge. The virtual BMS may only encode verified and authorized limits and handling rules.

### Physical transmission boundary

- Default physical TX to disabled with a separate enforceable boundary in the transport layer.
- Monitoring should use an approved passive/listen-only arrangement where supported. Do not assume that merely avoiding application-level send calls guarantees electrical non-interference.
- Do not add an active controller to a supported battery/inverter communication link without engineer approval.
- Prevent simulation adapters from opening physical transport devices. Test that violations are rejected before any send attempt.
- Require a verified protocol profile, verified single physical source, fresh required input, approved failure behavior and documented commissioning authorization before supervised physical use.
- If a fault occurs, invalidate stale proposed output and apply only the profile-specific, approved failure policy. Do not invent generic stop frames, fallback limits, keepalive behavior or assume silence is necessarily the safest response.
- Where the required failure behavior is unknown, block live operation entirely. Do not send unverified control messages to discover what happens.
- Do not automatically re-enable physical transmission after a fault, mode change or restart. Require the approved recovery procedure.
- Keep native battery and inverter protection mechanisms independent of the gateway. The electrical reviewer must assess hardware isolation, protection, power wiring, emergency shutdown and test instrumentation separately.

### Failure scenarios to test in software

- Battery offline, inverter offline, CAN error/bus-off, serial timeout and transport initialization failure.
- Missing, malformed, duplicate, out-of-order and stale messages.
- Partial field updates and mismatched device/profile identity.
- Unknown or denied permissions, invalid limits and native alarms/faults.
- Simulation/live provenance mix-up and unauthorized transmit attempts.
- Startup with no data, process crash/restart, reconnect and clock adjustment.
- API/dashboard unavailable, disk logging failure, full queue and internet outage.
- Recovery and transition evidence. No stale or fabricated healthy state.

## 8. Repository layout

Create a single private Git repository. Use a standard installable Python package under `src/` and a small TypeScript/React dashboard inside the same repository. The earlier proposed flat `src/` structure is refined here into a named Python package for cleaner imports and testing.

```text
multi-bms-gateway/
├── CLAUDE.md
├── README.md
├── pyproject.toml
├── .env.example
├── .gitignore
├── .github/
│   └── workflows/
│       └── ci.yml
├── src/
│   └── multi_bms_gateway/
│       ├── __init__.py
│       ├── main.py
│       ├── settings.py
│       ├── interfaces/
│       │   ├── base.py
│       │   ├── can_bus.py
│       │   ├── rs485.py
│       │   └── simulated.py
│       ├── drivers/
│       │   ├── base.py
│       │   ├── batteries/
│       │   │   ├── pylontech.py
│       │   │   └── synthetic.py
│       │   └── inverters/
│       │       ├── solis_s6.py
│       │       ├── solis_s7.py
│       │       └── synthetic.py
│       ├── core/
│       │   ├── models.py
│       │   ├── registry.py
│       │   ├── normalization.py
│       │   ├── aggregation.py
│       │   └── virtual_bms.py
│       ├── safety/
│       │   ├── state_machine.py
│       │   ├── validation.py
│       │   ├── fault_handler.py
│       │   └── tx_policy.py
│       ├── diagnostics/
│       │   ├── snapshots.py
│       │   ├── event_store.py
│       │   └── health.py
│       ├── api/
│       │   ├── app.py
│       │   └── routes.py
│       └── simulator/
│           ├── battery.py
│           ├── inverter.py
│           ├── scenarios.py
│           └── replay.py
├── config/
│   ├── simulation.yaml
│   ├── monitoring.example.yaml
│   └── profiles/
│       ├── synthetic_demo.yaml
│       ├── pylontech_us5000.yaml
│       ├── solis_s6.yaml
│       └── solis_s7.yaml
├── dashboard/
│   ├── package.json
│   └── src/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── safety/
│   └── fixtures/
│       ├── synthetic/
│       └── replay/
├── scripts/
├── deploy/
│   └── systemd/
└── docs/
    ├── architecture.md
    ├── protocol-maps/
    ├── compatibility-matrix.md
    ├── hardware-bom.md
    ├── test-plan.md
    ├── decisions.md
    ├── progress.md
    └── limitations.md
```

Only create files with a defined responsibility. Empty profile placeholders must explicitly state unverified status and must fail closed. Keep synthetic fixtures, approved real capture fixtures and machine-specific settings segregated. Do not check in personal credentials, raw sensitive capture data or device secrets.

## 9. Proposed technology stack and implementation conventions

| Area | Choice |
| --- | --- |
| Edge platform | Linux / Raspberry Pi OS on Pi 4B |
| Python runtime | Python 3.11+ as a proposed baseline. Confirm target OS and pin the supported version. |
| CAN | SocketCAN on Linux and python-can |
| Serial | PySerial, only for supported diagnostic protocol |
| Data contracts | Pydantic |
| Configuration | Validated YAML and environment variables for local environment settings |
| Backend | FastAPI, Uvicorn |
| Persistence | SQLite with a bounded event-retention policy |
| Dashboard | React, TypeScript and Vite, local deployment |
| Testing | pytest, deterministic clocks, synthetic transport, Linux virtual CAN where available |
| Code quality | Ruff, type checking, automated tests and CI |
| Deployment | Python virtual environment, pinned dependencies, systemd, health reporting and watchdog design |

These are implementation choices, not requirements to install every dependency on Day 1. No external proprietary protocol code or services are required to implement the initial simulated skeleton.

Keep the core independent of FastAPI, React and physical adapters. Use dependency injection for transport, clocks and event storage. A simple single-process application is sufficient initially. Separate the timing-sensitive communication worker from blocking API/database/UI work using a well-defined concurrency strategy and bounded queues. Shared state must be synchronized and exposed as coherent snapshots.

Use monotonic clocks for scheduling and tests. Do not claim real-time guarantees from a general-purpose Linux/Python process. Measure jitter, processing delays, queue backpressure and missed deadlines before physical operation. Profile-specific requirements must be verified, not chosen by guesswork.

Prefer:
- Type-annotated interfaces and dataclasses or Pydantic models where appropriate.
- Explicit errors rather than broad exception swallowing.
- Structured logs with device ID, profile, mode, severity, reason and timestamps.
- Graceful shutdown and bounded memory/storage.
- Readable, reproducible CLI entry points.
- A testable single source of truth for device state, not multiple conflicting copies in UI and drivers.
- Dependency versions, documentation and package scripts verified on the chosen development environment before CI declares them working.

### Proposed adapter contracts

Transport contracts should distinguish receiving from transmitting. Do not grant TX capability to a read-only transport. A battery driver should accept a received frame or diagnostic response and produce a typed field update with identity, quality and provenance. An inverter profile should handle incoming documented messages and produce a validated output only through the safety decision and send policy.

Proposed logical flow:

```text
Transport receive
  -> profile decoder
  -> validated field update
  -> device registry / normalization
  -> coherent snapshot
  -> single-device state or simulated aggregation
  -> safety decision
  -> inverter profile encoder
  -> output policy check
  -> permitted transport sink

Registry, safety and communication health
  -> diagnostic snapshots
  -> local API / event store / dashboard
```

The driver API, field names and package layout can be refined through small pull requests. Preserve the separation of responsibilities and all scope/safety constraints.

## 10. Local API and monitoring dashboard

The dashboard is initially an engineering tool. It should not be a replica of an existing app. The reference application, Inverterzone, is useful for understanding monitoring conventions, but does not establish the requirements of our inverter-facing protocol.

Proposed API endpoints, all read-only:

| Method and path | Purpose |
| --- | --- |
| GET /health | Process and dependency health |
| GET /api/v1/gateway | Runtime mode, interface status, TX policy state and last error |
| GET /api/v1/batteries | Per-device snapshots with field validity and freshness |
| GET /api/v1/batteries/{device_id} | Device details and current faults |
| GET /api/v1/aggregate | Simulated aggregate or clearly labelled single-battery state |
| GET /api/v1/inverter | Verified profile status, last received message metadata and TX state |
| GET /api/v1/events | Paginated diagnostic events |
| GET /api/v1/events/export | Authorized bounded export |

Do not add write endpoints for limits, charge/discharge, inverter configuration or live-mode switching. Bind locally by default. If authorized LAN access is introduced, require appropriate access control and network restrictions. Do not expose the gateway directly on the public internet.

UI should include:

- Gateway status, current operating mode and freshness indicators.
- Battery cards and a per-device detail view containing readings, units and unknown states.
- Interface health and inverter communication status.
- Native faults, communication errors and timestamped events.
- Export for engineering review.
- Persistent simulation/replay badge where applicable. Live, simulated, stale and unavailable values must be visually distinguishable.

Start with periodic polling at a reasonable configurable UI cadence. WebSocket/SSE is optional if needed. The display cadence and network/API failures must not change the inverter communication timing or safety behavior. No consumer accounts or cloud services are required.

## 11. Hardware readiness and secure deployment

### Proposed bill of materials

- Raspberry Pi 4B with suitable protected power supply, reliable storage and enclosure.
- Two independent electrically isolated CAN interfaces, proposed as a dual isolated CAN HAT.
- Optional isolated RS-485 adapter for documented diagnostics.
- Independent CAN analyzer for approved baseline observation.
- Manufacturer-approved model-specific communication accessories.
- An engineer-approved test environment, protection hardware and instrumentation.

The BOM is provisional. Confirm the actual devices, electrical interfaces, required isolation, compatibility and environmental requirements before purchasing or installing equipment. No pinout, cable mapping, voltage range, termination value or live electrical procedure is implied by this document.

### Deployment principles

- Ship reproducible simulation setup instructions first.
- Keep all physical adapter setup separate from developer setup.
- Use least-privilege service configuration and protected local settings.
- Avoid internet dependencies for essential gateway operation.
- Pin dependency versions, track configuration versions, and provide diagnostic logs and rollback guidance.
- Use bounded retention for logs and captures. Restrict engineering access.
- Design systemd restart/monitoring support without automatic physical TX recovery.
- Validate deployment on the intended Pi and record actual CPU load, memory, temperatures, storage, timing and reconnect behavior where relevant.

## 12. Verification strategy

### Test layers

| Layer | Expected evidence |
| --- | --- |
| Unit | Decoder behavior against authorized or synthetic fixtures, normalization, field freshness, state transitions, validation, aggregation and output policy |
| Integration | Two independent simulated sources, end-to-end typed state, safety decisions, virtual BMS and isolated output sink |
| Negative/safety | Mode separation, denied TX, invalid/stale critical values, disconnects, faults, restart, queue overflow, missing profile and poisoned simulation data |
| Replay | Deterministic results on authorized recorded traces. Preserve evidence about observed vs expected behavior. |
| API/UI | Read-only endpoints, accurate quality indicators, offline behavior and simulated/live differentiation |
| Platform | Installation and runtime behavior on the target OS, virtual CAN and Pi when available |
| Physical | Only after engineering approval. Profile-specific comparison with manufacturer-supported baseline and approved test procedure. |

The python-can in-process virtual interface is useful for early tests but does not reproduce physical bus arbitration, wiring faults or actual CAN timing. For Linux multi-process integration testing, virtual CAN can be used. Neither replaces physical validation.

Test missing or unknown values as rigorously as normal values. Use deterministic fake clocks instead of long sleeps. CI must not require real battery or inverter hardware and must not have access to physical TX interfaces.

### Compatibility evidence

Maintain a matrix with one row per tested exact battery, inverter, firmware, regional profile and operating mode. Record evidence type, test date, supported field coverage, protocol status, safety review, blockers and decision. Use statuses such as unverified, simulation-only, read-only verified, supervised test passed, blocked and not supported.

The absence of an error in simulation is not a live compatibility result. An inverter accepting frames does not by itself prove safe charging/discharging behavior.

## 13. Four-week delivery plan

Work can proceed in parallel, but physical integration is gated by evidence and engineering approval. Four weeks is the delivery timebox, not a guarantee that vendor documentation or live equipment approval will arrive in time.

| Week | Engineering focus | Exit criteria |
| --- | --- | --- |
| 1 | Scaffold repository, typed contracts, simulated transport and initial end-to-end pipeline. In parallel, confirm actual hardware/firmware, obtain verified profiles and baseline evidence, prepare read-only acquisition and BOM. | Simulation runs on a development laptop, foundational tests pass, verified data gaps are recorded and approved observation readiness is documented. |
| 2 | Implement verified Pylontech decoding where evidence exists, field-level normalization, registry and simulated aggregation. Develop diagnostic API and virtual BMS interfaces in parallel. | Device snapshots and communication health work. Verified values can be compared to authorized reference readings when available. |
| 3 | Complete synthetic and verified-profile virtual BMS simulation/replay, safety-state and TX-policy tests, local dashboard, logging, supervised test plan and readiness review. | End-to-end tests and negative tests pass. Live profile remains blocked if evidence or safety sign-off is incomplete. |
| 4 | Conduct only approved supervised S6 integration tests, perform independent S7 assessment, measure reliability, finalize deployment and handover. | Evidence-based compatibility matrix, demonstration, source code, documentation, known limitations and release decision. Proposed 72-hour endurance test only if authorized and feasible. |

### Suggested parallel ownership

- Embedded/protocol developer: transports, hardware-independent driver interfaces and authorized protocol evidence.
- Core developer: state model, registry, normalization, simulated aggregation and safety state engine.
- Inverter integration/test developer: virtual BMS, profile adapter, simulator/replay and negative tests.
- Full-stack developer: local API, diagnostics, UI and deployment collaboration.
- Technical lead and qualified electrical reviewer: architecture decisions, approved failure behavior, physical validation and go/no-go decisions.

These are suggested workstreams, not a required team size.

## 14. Immediate implementation task for Claude Code

Start **now** with Milestone M0. Hardware documentation work can happen in parallel. Do not wait for the exact device models to initialize the software.

### M0: Hardware-independent vertical slice

1. Initialize the repository/package, README, `pyproject.toml`, Git ignores, configuration and CI. Preserve existing files if the repository is not empty.
2. Implement typed transport frames and a synthetic in-process CAN-like transport. The simulation must not access physical devices.
3. Implement two independent synthetic battery drivers with different artificial layouts, scales and fault encodings as defined in the [protocol evidence register](docs/protocol-evidence-register.md).
4. Implement normalized device state and a registry for two simulated batteries with independent identities.
5. Implement field-level validation and freshness, distinguishing valid, stale, missing, invalid and unsupported data.
6. Implement a minimal deterministic safety-state evaluator and output policy. Ensure physical TX is unavailable in M0.
7. Implement a synthetic inverter peer and separate virtual BMS adapter interface. M0 selects sim-A only for permitted synthetic output; sim-B remains visible and cannot replace A on failure. Week 2 adds a separately selected synthetic aggregate under [F03](docs/specs/F03-device-state.md).
8. Add a local read-only FastAPI service exposing gateway status and snapshots.
9. Add automated tests for both normal data flow and blocked/unsafe cases.
10. Provide a reproducible run command and record blockers/future steps. Do not implement guessed Pylontech or Solis messages.

### Proposed developer experience

Once the package exists, make the following commands work or document the exact supported equivalent:

```bash
python -m venv .venv
# Activate the environment for the developer's operating system.
python -m pip install -e ".[dev]"
python -m multi_bms_gateway.main --config config/simulation.yaml
python -m pytest
```

The editable install, dev dependency group, CLI flags and module entry point are implementation targets, not existing commands. Verify them before declaring M0 complete. Keep the default run command simulation-only and safe for laptops.

### M0 definition of done

- A developer can clone the repository, install dependencies and start the simulator using documented commands.
- Two independently simulated batteries produce normalized, distinguishable readings.
- API returns these readings with explicit simulation provenance and field validity.
- A simulated inverter peer receives only synthetic output through the safety evaluation pipeline.
- A missing/stale critical input, native synthetic fault, wrong mode or invalid profile cannot produce unapproved output.
- Tests demonstrate that simulation/replay cannot open or transmit through physical interfaces.
- No vendor message IDs, live wiring instructions or unverified operating limits are presented as factual.
- All automated tests run without batteries, inverters or Raspberry Pi hardware.

After M0, proceed to evidence-backed device-specific driver development. Keep physical operation disabled until all approval gates are met.

## 15. Overall V1 acceptance criteria

| ID | Acceptance criteria |
| --- | --- |
| AC-01 | Supported documented battery readings match the approved reference within specified resolution. Missing fields are clearly unavailable. |
| AC-02 | The verified S6 profile passes agreed simulation/replay scenarios. If supervised live testing is authorized, the inverter recognizes the interface and performance is assessed against verified operating limits. S7 is independently assessed. |
| AC-03 | Communication failures, invalid/stale data, native faults, mode violations, restarts and internet outages produce documented, approved behavior without bypassing native protection. |
| AC-04 | At least two simulated batteries are supported through driver abstractions without redesigning the core. Complete a proposed 72-hour supervised endurance test only if authorized and feasible. |
| AC-05 | Local API and diagnostic dashboard display telemetry, communication status, errors, freshness and provenance without controlling the inverter. |
| AC-06 | All agreed engineering deliverables are present, installation is reproducible and the compatibility matrix and limitations accurately report actual evidence. |

Agree on model-specific critical fields, timing tolerances, allowed limits, fault responses, operating conditions and test success metrics with the technical lead and electrical reviewer before any physical test. Do not invent numerical acceptance thresholds for hardware.

A blocked criterion is reported as blocked, not as a pass. A simulation-only outcome must be labelled accordingly.

### Handover package

- Version-controlled source code and configuration.
- Working laptop simulation and prototype deployment where validated.
- Driver contracts, verified protocol profiles, evidence-backed compatibility matrix.
- Local diagnostic API and dashboard.
- Hardware BOM, installation and troubleshooting instructions.
- Automated tests, test reports and approved integration evidence.
- Documented unresolved risks, limitations, licenses and V2 recommendations.

For physical virtual BMS validation, require the verified working supported-pair trace under TASK-017 and the separate commissioning gates. Possible battery requests, handshake exchanges and heartbeats need verified roles, payloads, cadence and failure behavior before physical battery TX can be considered. Passive monitoring stays receive-only.

## 16. V2 and product evolution

V1 occupies both channels of the proposed hardware. Supporting additional independent buses requires more interfaces, or independently verified addressing on a permitted shared topology. See [interface binding](docs/architecture.md). V1 still permits only one physical battery.

V2 will introduce **multiple additional battery manufacturers**, not just one additional brand. The specific manufacturer candidates and inverter expansion will be prioritized separately.

The reusable architecture should enable new verified drivers and device profiles without rewriting the gateway's core. However, support for a communication profile does not imply that its associated batteries can be electrically combined. Live mixed-brand interoperability is a separate engineering phase requiring approved topology, manufacturer requirements, electrical protection, fault handling, system-level tests and applicable compliance review.

Potential later features, not V1 commitments:

- Additional verified battery and inverter profiles.
- Approved multi-battery policies for explicitly qualified combinations.
- Industrial gateway hardware, hardened deployment and certification planning.
- Remote read-only fleet monitoring and analytics.
- Operational support and a commercial device management platform.

Avoid speculative V2 features in V1 code unless they are small extension points needed for the agreed architecture.

## 17. Open issues and source of truth

| Open issue | How to resolve | Blocking |
| --- | --- | --- |
| Exact Pylontech and Solis model/firmware | Record physical unit labels and authorized support documentation | Physical profile and live testing |
| Relevant regional compatibility and warranty | Confirm with manufacturer and approved product lists | Physical deployment |
| Complete protocol definitions and traffic roles | Obtain legitimate documentation and approved observation evidence | Actual decode/encode implementation |
| Bus configuration, link characteristics and diagnostic access | Verify with manuals and electrical reviewer | Physical communication |
| Independent S7 compatibility | Verify exact profile and run separate tests | S7 support claim |
| Required timing, field freshness and safe failure/recovery behavior | Agree from documentation and supervised test plan | Any live TX |
| Electrical approval, protection and physical test environment | Qualified power electronics engineer review | Any physical live integration |
| Manufacturer restrictions on gateway use and third-party software licenses | Obtain authorization and review applicable terms | Reuse/distribution or live use as applicable |

### Reference documents and starting points

- [Smart Logics Multi-BMS Gateway V1 Scope of Work (Google Doc)](https://docs.google.com/document/d/1ARZa4h6ORZfp4nhqvFUos_rPwLpjycgbqgVko3InNp4/edit). Existing stakeholder scope. The later agreed amendments are the four-week timebox and multiple additional manufacturers in V2.
- [Solis third-party battery compatibility guidance](https://solis-service.solisinverters.com/en/support/solutions/articles/44002816058-battery-compatibility-with-solis). Verify exact model/region and approved configuration. Not a guarantee of gateway approval.
- [Solis battery communication ports guide](https://solis-service.solisinverters.com/en/support/solutions/articles/44002484785-communication-ports-for-battery-connection). Obtain model-specific documentation before physical use.
- [Solis official battery compatibility list guidance](https://solis-service.solisinverters.com/en/support/solutions/articles/44002547213-solis-battery-compatibility-list). Check the latest list for actual test equipment.
- [Linux SocketCAN documentation](https://docs.kernel.org/networking/can.html). Transport APIs and virtual CAN.
- [python-can virtual interfaces](https://python-can.readthedocs.io/en/stable/virtual-interfaces.html). Hardware-independent test options.
- [Pylontech](https://en.pylontech.com.cn/). Obtain the exact battery user manual, datasheet and authorized message-level documentation.
- [Inverterzone](https://inverterzone.pk/). Monitoring product reference only.

The source of truth for scope is the agreed stakeholder brief and recorded project decisions. The source of truth for hardware behavior is the verified device-specific evidence, not this file or any generated example. This document consolidates the scope and implementation recommendations. No live hardware interoperability has yet been demonstrated.

## 18. Final direction

Build the gateway first. Make it possible to run the entire simulation pipeline on an ordinary development machine. Use modular drivers, trustworthy data models, explicit safety decisions and independent transport boundaries. Then integrate documented real device behavior incrementally and verify it using authorized tests.

The ultimate outcome is a scalable communication gateway for qualified battery/inverter interoperability. The V1 outcome is a credible, testable Pylontech/Solis foundation, with honest evidence of what is verified, what is simulated and what remains blocked.
