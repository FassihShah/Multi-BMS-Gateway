# Smart Logics Multi-BMS Gateway

TASK-001 provides a one-shot startup check for the laptop simulation. It validates the configuration, exchanges one startup event in memory, prints its mode and destination as JSON, and exits. Battery telemetry and the virtual inverter are later M0 tickets.

## Run locally

From the checkout root, create a Python 3.12 virtual environment with `python -m venv .venv`. Activate it with `.\.venv\Scripts\Activate.ps1` on Windows or `source .venv/bin/activate` on Linux.

```sh
python -m pip install -r requirements-dev.lock
python -m pip install --no-build-isolation --no-deps -e .
python -m pip check
python -m multi_bms_gateway.main --config config/simulation.yaml
```

Once installed, the startup check runs offline. The sample configuration selects an in-process destination. Unsupported values or extra configuration keys exit with status 2 before transport creation.

## Verify changes

```sh
python -m ruff check src tests
python -m ruff format --check src tests
python -m mypy src tests
python -m pytest -q
```

The [delivery plan](docs/phases.md) defines the M0 milestones. See [execution memory](docs/memory.md) for the latest verification results.
