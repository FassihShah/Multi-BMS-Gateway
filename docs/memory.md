# Smart Logics gateway execution memory

Checkpoint: 2026-12-22. Week 1, M0. TASK-001 is implemented locally and in review on `codex/task-001-simulation-scaffold`. The branch starts at `3095201`. Kickoff changes are uncommitted.

The package in `src/multi_bms_gateway/` validates the simulation configuration before constructing its only transport, a bounded in-process channel with an injectable clock. The CLI emits one startup event and exits. The [README](../README.md) contains the installation and run commands. Package metadata, development lock, sample YAML, startup tests, Git ignores, repository instructions and a GitHub Actions workflow were added.

## Local verification

On Windows with Python 3.12.16 in a fresh project virtual environment, the editable package built and installed. The pinned dependencies matched the environment and `python -m pip check` passed.

- `python -m multi_bms_gateway.main --config config/simulation.yaml` emitted a synthetic in-process startup event.
- `python -m pytest -q --basetemp=.venv/task001-test-tmp` passed all eight tests, including six rejected configurations with zero calls to the transport factory (AT-SIM-001-02).
- `python -m ruff check src tests`, `python -m ruff format --check src tests` and `python -m mypy src tests` passed.

Hosted Linux CI and peer review remain pending. No physical tests or deployment took place. TASK-002 is the next development ticket after scaffold review: register the two independent synthetic battery drivers and verify normalized snapshots. See [delivery dependencies](phases.md) and the [wire fixtures](protocol-evidence-register.md).
