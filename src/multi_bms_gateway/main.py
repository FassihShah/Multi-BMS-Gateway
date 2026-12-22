import argparse
import json
from collections.abc import Sequence
from pathlib import Path

import yaml
from pydantic import ValidationError

from .settings import SimulationSettings
from .simulation import SimulationTransport


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Start the local gateway simulation")
    parser.add_argument("--config", type=Path, default=Path("config/simulation.yaml"))
    args = parser.parse_args(argv)
    try:
        settings = SimulationSettings.load(args.config)
    except (OSError, UnicodeError, yaml.YAMLError, ValidationError) as error:
        parser.exit(2, f"Invalid simulation configuration: {error}\n")

    transport = SimulationTransport()
    transport.start()
    event = transport.receive()
    print(
        json.dumps(
            {
                **settings.model_dump(),
                "event": "simulation_started",
                "received_at_monotonic": event.received_at_monotonic,
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
