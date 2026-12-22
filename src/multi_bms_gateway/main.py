import argparse
import json
from collections.abc import Sequence
from pathlib import Path
from uuid import uuid4

import yaml
from pydantic import ValidationError

from .core.clock import ManualClock, SystemClock
from .core.models import FieldGroup, SourceMode
from .core.registry import DeviceBinding, Registry
from .drivers import BATTERY_DRIVERS
from .interfaces.simulated import SimulationTransport
from .settings import SimulationSettings
from .simulator.scenario import run_scenario


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Start the local gateway simulation")
    parser.add_argument("--config", type=Path, default=Path("config/simulation.yaml"))
    args = parser.parse_args(argv)
    try:
        settings = SimulationSettings.load(args.config)
    except (OSError, UnicodeError, yaml.YAMLError, ValidationError) as error:
        parser.exit(2, f"Invalid simulation configuration: {error}\n")

    run_id = uuid4().hex
    clock = ManualClock(utc_now=SystemClock().utc())
    transport = SimulationTransport(run_id, clock)
    registry = Registry(
        run_id=run_id,
        source_mode=SourceMode.SIMULATION,
        bindings=[
            DeviceBinding(d.device_id, d.interface, BATTERY_DRIVERS[d.profile])
            for d in settings.devices
        ],
        freshness_s={
            FieldGroup.MEASUREMENT: settings.freshness_s.measurement,
            FieldGroup.PERMISSION: settings.freshness_s.permission,
        },
        clock=clock,
    )
    print(
        json.dumps(
            {
                "event": "simulation_started",
                "mode": settings.mode,
                "source": settings.source,
                "profile": settings.profile,
                "destination": settings.destination,
                "run_id": run_id,
            }
        )
    )
    run_scenario(
        [(d.interface, d.profile) for d in settings.devices],
        clock,
        transport,
        registry,
    )
    print(registry.snapshot().model_dump_json())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
