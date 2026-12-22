# Smart Logics gateway execution memory

Checkpoint: 2026-12-22. Week 1, M0. TASK-001 is committed as `b016ad9` and in review; [hosted CI](https://github.com/FassihShah/Multi-BMS-Gateway/actions) passed for it. TASK-002 is implemented on `codex/task-002-battery-snapshots`, branched from that commit.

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

Hosted CI and peer review for TASK-002 are pending. No physical tests or deployment took place. TASK-003 is next. See [delivery dependencies](phases.md).
