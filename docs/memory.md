# Smart Logics gateway execution memory

Checkpoint: 2026-12-28. TASK-001 to TASK-004, TASK-006, TASK-007 (artificial traces), TASK-009 to TASK-011, TASK-015, TASK-016, TASK-018, TASK-019 and the TASK-005 records are merged into `main`; TASK-005 stays open for equipment details. Readability fixes to TASK-010 are on `task/010-readability-checks`. TASK-008, 012, 013, 014 and 017 are blocked on equipment, evidence or approval. Peer review, owner acceptance and the offline reproduction on a fresh laptop are still open.

## TASK-016

A [handover and acceptance record](handover.md) states the release as simulation and replay only, traces the six stakeholder anchors and every acceptance test to a result or blocker, and lists open tickets, limitations, licenses and later work. A [build script](../scripts/build_release.py) writes the source, wheel, configuration schema and a manifest of digests to `dist/`. Hosted CI now runs it.

Choices made during implementation, for review:

- The release folder is built from a clean commit and is not stored in the repository.
- The manifest lists declared dependency licenses. The project has no license file; the owner needs to decide.

| Test | Result | Limit of the evidence |
| --- | --- | --- |
| AT-OPS-001-01 | Partly run | Installed from a rehearsal release into a new folder and environment on the same machine; 186 tests, both scenarios, replay and the live stale-permission case passed. No second laptop, internet not disconnected. |
| AT-AUD-001-01 | Partly run | Three claims traced in the handover. No approved retention or export policy exists to check against. |

## TASK-019

An [inverter CAN adapter](../src/multi_bms_gateway/interfaces/inverter_can.py) takes inbound requests and lends a sender to a [CAN sink](../src/multi_bms_gateway/interfaces/inverter_sink.py). Sending still goes only through the [output gate](../src/multi_bms_gateway/safety/tx_policy.py). The application does not import the adapter and never builds a CAN sink or a session.

The gate now accepts a CAN sink as well as the in-process sink, but only with a session bound to the same channel. This widens the earlier in-process-only rule and needs technical lead review.

Choices made during implementation, for review:

- Listen mode is the default. A sender is opened only in supervised mode with a verified contract.
- The battery and inverter channels must resolve to different, expected adapters before either mode opens.
- Only the declared request is answered. Replies must use a declared frame id and fit 8 bytes.
- A bus error, backlog, close or uncertain send latches the session and drops every grant. Reopening needs explicit recovery and a new grant.
- The synthetic inverter reply is 9 bytes and cannot be sent over classic CAN. Tests use a fixture reply.
- Request-driven replies only. No timed or heartbeat output exists, and no profile evidence calls for one.

| Test | Result | Limit of the evidence |
| --- | --- | --- |
| AT-INV-001-04 | Passed with a fake backend | Fixture request and reply. Says nothing about a real adapter or inverter. |

## TASK-018

A [battery CAN adapter](../src/multi_bms_gateway/interfaces/battery_can.py) works against a [backend protocol](../src/multi_bms_gateway/interfaces/can.py), and a [separate gate](../src/multi_bms_gateway/safety/battery_tx.py) is the only path to a battery-side send. The application imports neither. Only the [fake backend tests](../tests/test_battery_can.py) use them.

No hardware backend or CAN library was added. A SocketCAN backend belongs with the hardware-capable build in TASK-013.

Choices made during implementation, for review:

- Monitoring is the default. It asks the backend for listen-only reception and opens no sender.
- A sender is opened only in supervised mode with a verified contract. Sending also needs a battery-side grant; inverter authority does not count.
- A channel must resolve to its configured adapter, and supervised mode must name a different inverter adapter. Both are checked before opening.
- Bus-off, overrun, a read error or a backlog over the limit closes the port, discards unread frames and marks the battery's fields invalid until new frames arrive.
- A missed reply or an uncertain send latches the battery gate. Nothing is retried. Recovery needs an explicit call and a new grant.
- Late or unrequested replies are discarded. Extended and remote frames are rejected.
- Batch, backlog and retry limits are placeholders, not measured or profile values.

| Test | Result | Limit of the evidence |
| --- | --- | --- |
| AT-BAT-002-02 | Passed with a fake backend | Says nothing about a real adapter's identification, listen-only behaviour or error states. |
| AT-BAT-003-01 | Passed with a fake backend | The exchange contract is a fixture. No battery message is verified. |

## TASK-015

The [S7 assessment](s7-assessment.md) records S7 as unverified. The global Solis battery list read (V3.9) has no S7 model in any model list. S7 manuals and datasheets were not readable as text and remain unreviewed. AT-INV-002-02 is partly run.

## TASK-011

A [session policy](../src/multi_bms_gateway/safety/session.py) holds run-scoped grants in memory and the [output gate](../src/multi_bms_gateway/safety/tx_policy.py) consults it at submission. The application never builds a session; only the [mock harness](../tests/test_supervision.py) does, with the in-process sink as the spy.

Choices made during implementation, for review:

- A grant is bound to run, source battery, interface and profile. The interface is part of the grant but is not checked against a real adapter.
- A native fault or a lost link latches the session until an explicit recovery, followed by a new grant. A link loss is noticed when a send is attempted.
- One defined fault response can pass once per fault, under its own grant.
- The harness relabels simulated evidence as `mock_physical`. No commissioning record, operator channel or activation interface exists.
- A full simulation queue rejects new frames. Treating input overrun as a latched fault belongs with the CAN adapters.

| Test | Result | Limit of the evidence |
| --- | --- | --- |
| AT-SAFE-002-01, 002-03, 002-04 | Passed in the mock harness | No physical backend or verified profile. |
| AT-SAFE-003-01, 003-02 | Passed in the mock harness | The fault response is a fixture, not an equipment policy. |
| AT-REL-001-01 | Passed | Simulation queues and an unwritable event database. No timing or load measurement. |

## TASK-010

A [static dashboard](../src/multi_bms_gateway/api/static) is served by the local API. It uses plain HTML, CSS and JavaScript with no build step or new dependency.

Choices made during implementation, for review:

- Added `GET /api/v1/overview` so that one poll reads one snapshot and the parts cannot disagree. The page polls once a second.
- Event filtering by battery happens within each page, in the browser.
- The server does not report export limits or a retry time, so the page explains each refusal instead.

| Test | Result | Limit of the evidence |
| --- | --- | --- |
| AT-DIAG-001-01 | Passed in a browser walkthrough | Simulation only. Expired permission, stopped server and aggregate view checked by hand; no automated browser test. |
| AT-UX-001-01 | Partly run | See the readability checks below. A screen reader pass, true browser zoom and reduced motion were not run. |
| Export denial | Passed | Empty, wrong, allowed and over-range requests; the credential field is cleared. Over-row, rate-limit and storage-failure messages were not seen in the browser. |
| No control | Passed | Write methods are rejected. |

### Readability checks, 2026-12-28

Run in the desktop app's built-in browser against the local simulation, on all four screens and a battery detail.

- Text contrast was at least 6.7:1, and control borders and the focus outline passed 3:1.
- No horizontal scroll at 320, 640 and 768 px. The 640 px width stands in for 200% zoom on a 1280 px screen.
- Fixed: links in panels were shorter than the 44 px minimum in the design.
- Fixed: on Overview, a redraw moved focus from a table link to the earlier link with the same id.
- Fixed: returning from a battery to the list did not restore focus to that battery's link.
- There is no JavaScript test runner, so these fixes are checked by hand only.
- The page redraws once a second. Whether that disturbs a screen reader is untested.

## TASK-007

[Replay](../src/multi_bms_gateway/simulator/replay.py) checks a whole fixture, then feeds it through the same registry, safety rules and output gate on the trace's own clock.

Choices made during implementation, for review:

- The safety evaluator now accepts `replay` provenance as well as `simulation`. The output gate still accepts only the in-process sink.
- Replay uses one source battery and the synthetic inverter; the aggregate stays simulation-only.
- Replay writes JSON lines to the console. It is not served by the API and records no events.
- Limits: 1 MiB per file, 10,000 frames, eight data bytes per frame.

| Test | Result | Limit of the evidence |
| --- | --- | --- |
| AT-SIM-002-01 | Passed on an artificial fixture | No authorized recording exists, so the real-trace case is blocked. |

## TASK-009

The communication worker turns changes between snapshots into [events](../src/multi_bms_gateway/diagnostics/recorder.py) and queues them; a separate thread writes them to a bounded [SQLite store](../src/multi_bms_gateway/diagnostics/event_store.py). Nothing in the safety path reads the store.

Choices made during implementation, for review:

- Retention and export limits in `settings.py` are placeholders (10,000 rows, 7 days; export 1,000 rows, 1 MiB, 1 day, 10 requests a minute). The technical lead has not set them.
- The export credential comes from `GATEWAY_EXPORT_CREDENTIAL`; without it export is disabled. Every attempt within the rate limit is audited.
- Only short identifiers, reason codes and listed detail keys are stored. Anything else is redacted.
- A failed batch is dropped and counted, not retried.
- Not covered: event loss on a killed process, disk-full on real hardware, and startup or restart events.

| Test | Result | Limit of the evidence |
| --- | --- | --- |
| AT-DIAG-002-01 | Passed | Placeholder limits. |
| AT-DIAG-001-02 | API part passed | Write methods are rejected on the new routes. Dashboard belongs to TASK-010. |
| AT-SEC-001-01 | Passed for stored, listed and exported events and logs | No configuration export or backup exists yet. |

Ruff, strict mypy, `pip check` and 83 tests passed locally. A live run recorded the permission expiry and returned an authorized export.

## TASK-006

[Aggregation](../src/multi_bms_gateway/core/aggregation.py) composes one registry snapshot for a fixed pair, selected by `config/simulation-aggregate.yaml`. The default configuration still feeds the peer from sim-A alone.

Choices made during implementation, for review:

- "Both members healthy" is read as: fresh voltage and SoC, and a known empty fault list, for each member. Permission and limit evidence is judged per direction.
- The aggregate reply (0x701) carries no voltage or SoC.
- A missing capacity makes only the SoC unavailable.
- The reported time to expiry is kept outside the decision the gate compares.

| Test | Result | Limit of the evidence |
| --- | --- | --- |
| AT-STATE-002-01 | Passed | Fixture capacities. |
| AT-STATE-002-02 | Passed | No physical path exists. Covers rejected configurations and a non-simulated member. |
| AT-STATE-002-03 | Passed | Both synthetic layouts send permissions and faults in one frame, so single-direction expiry is injected into the snapshot. |

Ruff, strict mypy and 75 tests passed locally.

## TASK-005

Added the [compatibility matrix](compatibility-matrix.md) and [hardware list](hardware-bom.md). The ticket stays open: no unit label, firmware, region, inventory or named reviewer is recorded, and no landed price was compared.

| Test | Result | Limit of the evidence |
| --- | --- | --- |
| AT-AUD-001-01 | Partly run | A synthetic field traces to the register and its test, a denied output to `tests/test_safety.py`, and the S7 claim to an explicit gap. Retention and export settings do not exist yet. |

## TASK-004

`--serve` runs the two synthetic batteries in real time on one communication thread, which publishes finished snapshots. The [API](../src/multi_bms_gateway/api/app.py) reads only those, on `127.0.0.1`. The demonstration steps are in the [README](../README.md).

Choices made during implementation, for review:

- Added FastAPI and Uvicorn (MIT, BSD-3-Clause), and httpx for tests. Their pins are in the development lock. Starlette warns that httpx support in its test client is deprecated.
- A snapshot older than 1 s, or a failed worker, is reported as `current: false`, and `/health` returns 503.
- The interactive API docs pages are off because they load assets from the internet.
- `/api/v1/aggregate`, events and export are not built. They belong to TASK-006 and TASK-009.

| Test | Result | Limit of the evidence |
| --- | --- | --- |
| AT-OPS-001-01 | Partly run | Stale permission shown through the API with both device IDs, provenance, reason and sink output. A clean virtual environment from the lock was used on the same machine. The internet was not disconnected and no second laptop was used. |
| AT-DIAG-001-01 | API part passed | Dashboard walkthrough belongs to TASK-010. |

## TASK-003

The [evaluator](../src/multi_bms_gateway/safety/evaluator.py) judges sim-A only. The [output gate](../src/multi_bms_gateway/safety/tx_policy.py) is the only caller of the in-process sink and re-evaluates current state at submission.

Choices made during implementation, for review:

- Voltage and SoC are critical for both directions in the synthetic profile.
- A native fault, or unavailable fault evidence, withholds both directions.
- A battery's explicit denial is valid evidence and is reported to the peer. When neither direction has valid evidence, nothing is sent.
- Any change to sim-A's state between encoding and submission discards the proposal. Updates from sim-B do not.
- Authorization grants are absent from M0. They belong to TASK-011.

| Test | Result | Limit of the evidence |
| --- | --- | --- |
| AT-SAFE-001-01 | Passed | Synthetic decision table. |
| AT-SAFE-002-02 | Passed | Fake clock, single thread. Uncertain submission is not modelled. |
| AT-INV-001-01 | Passed | Synthetic peer only. No vendor compatibility. |
| AT-INV-001-03 | Passed | |

Ruff, strict mypy and 53 tests passed locally, and hosted CI passed for `0904d05`. Peer review is to be recorded.

## TASK-002

Two driver modules (`synthetic-a-v1`, `synthetic-b-v1`) decode the frames in the [evidence register](protocol-evidence-register.md) into one typed registry with per-field quality and age. The CLI plays a scripted scenario and prints both snapshots. Commands are in the [README](../README.md).

Choices made during implementation, for review:

- Every synthetic frame carries a transport sequence number. A duplicate or older one is rejected.
- A malformed known message marks all fields it owns invalid and keeps the last good value and time. An unknown B fault code invalidates fault evidence only.
- A reported fault keeps device health `faulted` even after it goes stale.
- A SoC above 100% is rejected as out of range.
- A silent battery is shown by field expiry. A `disconnected` health state waits for link health in a later ticket.
- Freshness windows of 2 s in the sample configuration are test values only.

## Local verification

Windows, Python 3.12.16, project virtual environment. `pip check`, Ruff lint and format, strict mypy and `python -m pytest -q` (36 tests) passed, and the normal entry point printed both devices.

| Test | Result | Limit of the evidence |
| --- | --- | --- |
| AT-SIM-001-01 | Passed | Compares device states. Decisions arrive with TASK-003. |
| AT-SIM-001-02 | Passed | Includes physical-looking interfaces and unregistered profiles. |
| AT-SIM-003-01 | Passed | Synthetic layouts only. |
| AT-SIM-003-02 | Passed, review pending | Adding B left `core/`, `interfaces/`, settings and the entry point byte-identical, and sim-A output was unchanged. It also edited the driver registration, scenario and sample YAML. Safety, aggregation and virtual BMS do not exist yet. The hashes were a one-time local check. |
| AT-STATE-001-01 | Passed | Fake clock. |
| AT-STATE-001-02 | Passed | Zero current uses a test-only driver, since neither wire layout carries current. |

No physical tests or deployment took place. See [delivery dependencies](phases.md).
