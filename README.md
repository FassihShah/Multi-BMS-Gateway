# Smart Logics Multi-BMS Gateway

The laptop simulation runs two synthetic batteries (sim-A and sim-B) with different artificial frame layouts into one normalized registry. It validates the configuration, plays a three-second scripted scenario on a manual clock, prints three JSON lines and exits: a startup event, a snapshot of both devices, then the inverter exchange. Each second the safety evaluator judges sim-A and a synthetic inverter peer receives a reply only if the output gate allows it. Two replies are sent. After two seconds sim-A's permissions, limits and fault evidence are stale while its voltage and SoC stay valid, so nothing more is sent. sim-B is shown but never feeds the peer. The API is a later M0 ticket.

## Run locally

From the checkout root, create a Python 3.12 virtual environment with `python -m venv .venv`. Activate it with `.\.venv\Scripts\Activate.ps1` on Windows or `source .venv/bin/activate` on Linux.

```sh
python -m pip install -r requirements-dev.lock
python -m pip install --no-build-isolation --no-deps -e .
python -m pip check
python -m multi_bms_gateway.main --config config/simulation.yaml
```

Once installed, the startup check runs offline. The sample configuration selects an in-process destination and test-only freshness windows that are not hardware limits. Unsupported values or extra configuration keys exit with status 2 before transport creation.

## Verify changes

```sh
python -m ruff check src tests
python -m ruff format --check src tests
python -m mypy src tests
python -m pytest -q
```

The [delivery plan](docs/phases.md) defines the M0 milestones. See [execution memory](docs/memory.md) for the latest verification results.
