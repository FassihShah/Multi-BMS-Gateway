# V1 handover and acceptance record

Project: Smart Logics Multi-BMS Communication Gateway  
Owner: Technical lead (proposed, not yet named) · Status: Prepared, not accepted · Updated: 2026-12-24

## What this release is

**A simulation and replay demonstration. It is not a tested gateway for real equipment.** Synthetic batteries feed a synthetic inverter through the safety checks, with a local read-only dashboard, event history and export. Battery-side and inverter-side CAN adapters exist and pass tests against fake backends; the application does not load them and no hardware backend exists.

- No manufacturer message is verified. Pylontech, Solis S6 and Solis S7 are all unverified.
- Nothing has run on a Raspberry Pi, a CAN bus or a battery or inverter.
- No person has peer-reviewed the code, and the project owner has not accepted this scope.

Do not connect this software to electrical equipment.

## Release contents

`python scripts/build_release.py` writes `dist/release-<revision>/` from a committed revision:

| File | Contents |
| --- | --- |
| `source.zip` | Source, tests, [configuration](../config), artificial replay fixture, dependency lock and these documents |
| `multi_bms_gateway-0.1.0-py3-none-any.whl` | The built package, including the dashboard files |
| `config-schema.json` | Accepted configuration fields and limits |
| `manifest.json` | Revision, build environment, SHA-256 of each file above, profile list and declared dependency licenses |

The folder is not stored in the repository. Wheel digests identify one build; rebuilding may give a different digest for the same source.

Also part of the handover: [compatibility matrix](compatibility-matrix.md), [hardware list](hardware-bom.md), [cost model](costing/cost-model.md), [protocol evidence register](protocol-evidence-register.md), [S7 assessment](s7-assessment.md) and [execution memory](memory.md).

Mappings: only the synthetic definitions in the evidence register. There are no manufacturer mappings or verified driver contracts.

## Install and run from the release

Needs Python 3.12. Installing needs internet access or a prepared package cache; running does not. Unzip `source.zip` into an empty folder, copy the `.whl` file into it, then:

```sh
python -m venv .venv
```

Activate with `.\.venv\Scripts\Activate.ps1` on Windows or `source .venv/bin/activate` on Linux.

```sh
python -m pip install -r requirements-dev.lock
python -m pip install --no-deps multi_bms_gateway-0.1.0-py3-none-any.whl
python -m pip check
python -m multi_bms_gateway.main --config config/simulation.yaml
python -m pytest -q
```

The [README](../README.md) covers the live dashboard, the stale-permission demonstration, the two-battery scenario, replay and export.

## Troubleshooting

| What you see | Likely cause and action |
| --- | --- |
| `Invalid simulation configuration` and exit status 2 | An unknown key or unsupported value. Compare with `config-schema.json` and the sample files. |
| `Replay rejected` | The manifest's digest, permission statement or device association does not match the trace. |
| Dashboard says it shows the last reported view | The server stopped or cannot be reached. Restart it and reload. |
| `current: false` or `/health` returns 503 | The simulation loop stopped publishing. Restart the process. |
| Charging shows `permission_stale` after about 20 s | Expected in the demonstration. Change `--permissions-for`. |
| Export returns 401 or 403 | No credential sent, a wrong one, or `GATEWAY_EXPORT_CREDENTIAL` was not set when the server started. |
| `event_history` reports degraded | The event database cannot be written. Check the folder in `events.database`. |
| Port 8000 is in use | Start with `--port` and another number. |

## Stakeholder anchors

| Anchor | Result | Evidence | Blocker or gap |
| --- | --- | --- | --- |
| AC-01 · Battery readings | **Blocked** for real batteries. Synthetic field validity passed. | `tests/test_state.py`, `tests/test_drivers.py` | Exact unit, documentation and reference readings (TASK-005, TASK-008) |
| AC-02 · Inverter profile | **Blocked** for S6. **Unverified** for S7. | `tests/test_safety.py` (synthetic peer only), [S7 assessment](s7-assessment.md) | Exact units, authorized baseline trace, electrical approval (TASK-012, TASK-017, TASK-014) |
| AC-03 · Failure policy | Passed in simulation and with fake backends | `tests/test_safety.py`, `tests/test_supervision.py`, `tests/test_inverter_can.py`, `tests/test_battery_can.py` | Real device behaviour on fault or lost communication is unknown |
| AC-04 · Extensibility and endurance | Two independent simulated sources passed. 72-hour run **not run**. | `tests/test_drivers.py`, `tests/test_aggregate.py` | Endurance deferred: it needs equipment, a supervised window, staff and authorization |
| AC-05 · Diagnostics | Passed in part | `tests/test_api.py`, `tests/test_dashboard.py`, `tests/test_events.py`, browser walkthrough in [memory](memory.md) | Screen reader, zoom, contrast, reduced motion and full keyboard checks not run |
| AC-06 · Handover | Prepared, awaiting review | This record and the release folder | Peer review, second-laptop offline reproduction and owner acceptance |

## Acceptance tests

"Passed" covers only what the limit states. Automated cases run with `python -m pytest -q`.

| Test | Result | Limit or blocker |
| --- | --- | --- |
| AT-SIM-001-01, 001-02 | Passed | Synthetic inputs |
| AT-SIM-002-01 | Passed on an artificial trace | Real-trace case blocked: no permitted recording |
| AT-SIM-003-01, 003-02 | Passed | Synthetic layouts; 003-02 review pending |
| AT-STATE-001-01, 001-02 | Passed | Fake clock |
| AT-STATE-002-01, 002-02, 002-03 | Passed | Fixture capacities; simulation only |
| AT-SAFE-001-01, 002-02 | Passed | Synthetic decision table and fake clock |
| AT-SAFE-002-01, 002-03, 002-04, 003-01, 003-02 | Passed in the mock harness | No physical backend or verified profile |
| AT-INV-001-01, 001-03 | Passed | Synthetic peer only |
| AT-INV-001-02 | Not run, blocked | No S6 evidence |
| AT-INV-001-04 | Passed with a fake backend | Fixture request and reply |
| AT-INV-002-01 | Not run, blocked | No baseline, equipment or approval |
| AT-INV-002-02 | Partly run | S7 manuals not reviewed |
| AT-INV-002-03 | Not run, blocked | No authorized baseline trace |
| AT-BAT-001-01, 001-02, 002-01 | Not run, blocked | No Pylontech evidence |
| AT-BAT-002-02, 003-01 | Passed with a fake backend | No real adapter or battery message |
| AT-DIAG-001-01 | Passed in a browser walkthrough | Manual, simulation only |
| AT-DIAG-001-02, 002-01 | Passed | Placeholder retention and export limits |
| AT-SEC-001-01 | Passed for events and logs | No configuration export or backup exists |
| AT-REL-001-01 | Passed | Simulated faults; no timing or load measurement |
| AT-PERF-001-01 | Not run, blocked | No Pi and no verified timing limits |
| AT-UX-001-01 | Partly run | See AC-05 |
| AT-OPS-001-01 | Partly run | See [reproduction](#reproduction) |
| AT-AUD-001-01 | Partly run | See [traceability sample](#traceability-sample) |

## Open and conditional tickets

| Ticket | Disposition | Needed to continue |
| --- | --- | --- |
| TASK-005 equipment details | Open | Unit labels, firmware, region, inventory, named owners, prices |
| TASK-007 replay | Done for artificial traces; real case blocked | A permitted recording and a verified profile |
| TASK-008 Pylontech decoding | Not started, blocked | Exact-unit documentation or baseline and usage rights |
| TASK-012 S6 replay | Not started, blocked | S6 evidence and a permitted recording |
| TASK-013 Pi qualification | Not started, blocked | A Pi, a dual isolated CAN interface, a hardware CAN backend, timing limits |
| TASK-014 physical S6 pairing | Not started, blocked | TASK-008, 012, 013, 017 and written electrical approval |
| TASK-017 baseline capture | Not started, blocked | Permission to capture, approved procedure, qualified people |
| TASK-018 battery CAN adapter | Passed with a fake backend | Hardware backend and a real adapter |
| TASK-019 inverter CAN adapter | Passed with a fake backend | Hardware backend and a real adapter |

Pi deployment status: **not deployed.** No Pi package, service definition, backup or restore drill exists.

## Reproduction

Record each run of the steps above against the release it used.

| Date | Revision | Where | Result | Not covered |
| --- | --- | --- | --- | --- |
| 2026-12-24 | TASK-016 rehearsal build (main plus this ticket's files, before commit) | Developer Windows machine, new folder and virtual environment, installed from `source.zip` and the wheel | `pip check`, both scenarios, replay and 186 tests passed. Live server: permission expired while voltage stayed valid, export refused without a credential and allowed with one, a restart carried no permission forward. | Second laptop, internet disconnected, Linux install from the release |

## Traceability sample

| Claim sampled | Where it leads |
| --- | --- |
| A supported field: sim-A charge current limit | Frame A v1 / 0x502 in the [register](protocol-evidence-register.md), decoded in `drivers/synthetic_a.py`, checked in `tests/test_drivers.py`. Synthetic only. |
| A denied output: expired permission | `permission_stale` from `safety/evaluator.py`, refused at `safety/tx_policy.py`, checked by `test_at_inv_001_01_expired_permission_stops_output`. |
| An untested claim: S7 | Unverified row in the [matrix](compatibility-matrix.md), with the gap in the [assessment](s7-assessment.md). |

Retention and export settings are placeholders (10,000 rows, 7 days; export 1,000 rows, 1 MiB, 1 day, 10 requests a minute). There is no approved policy to check them against.

## Known limitations

- One source battery, or a fixed synthetic pair. The pair rules must not be applied to real batteries.
- The synthetic inverter reply is 9 bytes and does not fit classic CAN.
- Freshness windows, queue, batch and retry values are test values, not device limits.
- The API serves this computer only and has no sign-in for reading. Network access would need its own review.
- A killed process can lose queued events. Disk-full on real hardware and startup or restart events are not covered.
- The dashboard has no automated browser test.
- The output gate accepts a CAN sink when a session is bound to the same channel. This widened the earlier in-process-only rule and needs technical lead review.

## Licenses

`manifest.json` lists what each locked dependency declares. Most are MIT or BSD; `certifi` and `pathspec` declare MPL-2.0 and are used by development tools. This is not a legal review. **The project itself has no license file while the repository is public**; the project owner needs to decide the terms.

## Recommendations for later work

1. Collect unit labels, firmware and region, and ask Pylontech and Solis in writing about support and warranty for a gateway in the communication path.
2. Name the technical lead, protocol lead and electrical reviewer, and complete peer review of the safety and transmission code.
3. Obtain permission and capture a baseline of a supported pairing before writing any manufacturer mapping.
4. Then add a hardware CAN backend and qualify the Pi, with output disabled.
5. For V2, treat more than one real battery as a new safety design: each pack needs its own limits proven, including when another disconnects. Additional manufacturers each need their own evidence.

## Acceptance

| Role | Name | Decision | Date |
| --- | --- | --- | --- |
| Technical lead (evidence and limitations) | | Pending | |
| Qualified electrical reviewer (physical gates) | | Not applicable to this release; required before any physical work | |
| Project owner (demonstrated scope) | | Pending | |
