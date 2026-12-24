# Smart Logics Multi-BMS Gateway

The laptop simulation runs two synthetic batteries (sim-A and sim-B) with different artificial frame layouts into one normalized registry. It validates the configuration, plays a three-second scripted scenario on a manual clock, prints three JSON lines and exits: a startup event, a snapshot of both devices, then the inverter exchange. Each second the safety evaluator judges sim-A and a synthetic inverter peer receives a reply only if the output gate allows it. Two replies are sent. After two seconds sim-A's permissions, limits and fault evidence are stale while its voltage and SoC stay valid, so nothing more is sent. sim-B is shown but never feeds the peer. See below for the API.

## Run locally

From the checkout root, create a Python 3.12 virtual environment with `python -m venv .venv`. Activate it with `.\.venv\Scripts\Activate.ps1` on Windows or `source .venv/bin/activate` on Linux.

```sh
python -m pip install -r requirements-dev.lock
python -m pip install --no-build-isolation --no-deps -e .
python -m pip check
python -m multi_bms_gateway.main --config config/simulation.yaml
```

Once installed, the startup check runs offline. The sample configuration selects an in-process destination and test-only freshness windows that are not hardware limits. Unsupported values or extra configuration keys exit with status 2 before transport creation.

## Watch it through the local API

```sh
python -m multi_bms_gateway.main --serve --config config/simulation.yaml
```

This runs until Ctrl+C and listens on `127.0.0.1:8000` only (`--port` changes the port). Both batteries report every 0.25 s. They stop reporting permissions after 20 s (`--permissions-for` changes this).

| Read (GET only) | What it shows |
| --- | --- |
| http://127.0.0.1:8000/health | 200 while the simulation loop is publishing |
| http://127.0.0.1:8000/api/v1/gateway | Mode, safety state, battery health |
| http://127.0.0.1:8000/api/v1/batteries | Every field with value, unit, quality and age |
| http://127.0.0.1:8000/api/v1/inverter | Decision, reasons, whether a reply just went out, what the synthetic peer last received |

To demonstrate the stale permission, read the inverter route before 20 s: `state` is `ready` and `replied_this_cycle` is true. Read it again after about 22 s: `charge.reasons` includes `permission_stale`, `replied_this_cycle` is false and `replies_sent` no longer grows, while `/api/v1/batteries` still shows a valid voltage. A response with `current: false` is the last reported state, not the present one.

## Both batteries together

```sh
python -m multi_bms_gateway.main --config config/simulation-aggregate.yaml
```

This scenario feeds the synthetic peer from sim-A and sim-B as one fixed pair; add `--serve` to read it at `/api/v1/aggregate`. A direction is permitted only if both batteries allow it on fresh evidence, with the smaller of their two limits. A fault, unknown fault information or a silent battery blocks both directions. The SoC is weighted by made-up capacities and is for display only. These rules are test definitions and must not be applied to real batteries.

## Dashboard

With `--serve`, open `http://127.0.0.1:8000/`. It shows Overview, Batteries, Inverter and Events, works without internet access and has no controls over the gateway. To see the expired permission, start with `--permissions-for 20`, wait, then open sim-A. Stop the server with the page open to see the last reported view.

## Replay a trace

```sh
python -m multi_bms_gateway.main --replay fixtures/replay/artificial-a/manifest.yaml
```

Replay runs on the times in the trace, labels everything `replay`, and sends replies only to the in-process test sink. A manifest must say who allowed the trace to be used, identify the trace by its SHA-256, and tie every interface to a device and profile; otherwise nothing is replayed. The included trace is hand-made. No recording of real equipment exists in this project, and a manifest's `granted_by` field is a record, not proof of permission.

## Event history and export

With `--serve`, changes in safety state, device health and replies, rejected frames, denied outputs and export attempts are kept in `var/events.sqlite3`, bounded by row count and age. Read them newest first at `/api/v1/events`; follow `next_cursor` for older pages.

Export is disabled unless `GATEWAY_EXPORT_CREDENTIAL` is set in the server's environment. `/api/v1/events/export?start=...&end=...` then needs `Authorization: Bearer <credential>`, takes times with a time zone, and is limited in range, rows, bytes and request rate. Do not put the credential in a URL or a config file. If storage fails, the gateway keeps running and `/health` reports the event history as degraded.

## Release package

```sh
python scripts/build_release.py
```

This needs a clean working tree. It writes `dist/release-<revision>/` with the source, the built package, the configuration schema and a manifest of digests and dependency licenses. The [handover](docs/handover.md) explains how to install from it and what the release does and does not show.

## Verify changes

```sh
python -m ruff check src tests scripts
python -m ruff format --check src tests scripts
python -m mypy src tests scripts
python -m pytest -q
```

The [delivery plan](docs/phases.md) defines the M0 milestones. See [execution memory](docs/memory.md) for the latest verification results.
