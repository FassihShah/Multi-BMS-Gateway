import argparse
import json
import os
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path
from threading import Event, Thread
from uuid import uuid4

import uvicorn
import yaml
from pydantic import ValidationError

from .api.app import create_app
from .api.events import Events, ExportPolicy
from .core.clock import Clock, ManualClock, SystemClock
from .core.models import FieldGroup, SourceMode
from .core.registry import DeviceBinding, Registry
from .core.virtual_bms import AggregateBms, VirtualBms
from .diagnostics.event_store import EventStore, EventWriter
from .diagnostics.recorder import EventRecorder
from .diagnostics.snapshots import Publisher
from .drivers import BATTERY_DRIVERS
from .drivers.inverter_synthetic import SyntheticInverterProfile
from .drivers.inverter_synthetic_aggregate import SyntheticAggregateProfile
from .interfaces.inverter_sink import InProcessSink
from .interfaces.simulated import SimulationTransport
from .settings import EventSettings, SimulationSettings
from .simulator.live import LiveSimulation
from .simulator.replay import ReplayRejected, replay
from .simulator.scenario import run_scenario


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Start the local gateway simulation")
    parser.add_argument("--config", type=Path, default=Path("config/simulation.yaml"))
    parser.add_argument(
        "--serve",
        action="store_true",
        help="keep running and serve the read-only API on 127.0.0.1",
    )
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument(
        "--permissions-for",
        type=float,
        default=20.0,
        metavar="SECONDS",
        help="with --serve: batteries stop reporting permissions after this long",
    )
    parser.add_argument(
        "--replay",
        type=Path,
        metavar="MANIFEST",
        help="replay a described trace into the test sink instead of simulating",
    )
    args = parser.parse_args(argv)
    if args.replay:
        if args.serve:
            parser.error("--replay cannot be combined with --serve")
        try:
            records = replay(args.replay)
        except ReplayRejected as error:
            parser.exit(2, f"Replay rejected: {error}\n")
        for record in records:
            print(json.dumps(record))
        return 0
    try:
        settings = SimulationSettings.load(args.config)
    except (OSError, UnicodeError, yaml.YAMLError, ValidationError) as error:
        parser.exit(2, f"Invalid simulation configuration: {error}\n")

    run_id = uuid4().hex
    clock: Clock = (
        SystemClock() if args.serve else ManualClock(utc_now=SystemClock().utc())
    )
    transport = SimulationTransport(run_id, clock)
    freshness = {
        FieldGroup.MEASUREMENT: settings.freshness_s.measurement,
        FieldGroup.PERMISSION: settings.freshness_s.permission,
    }
    registry = Registry(
        run_id=run_id,
        source_mode=SourceMode.SIMULATION,
        bindings=[
            DeviceBinding(d.device_id, d.interface, BATTERY_DRIVERS[d.profile])
            for d in settings.devices
        ],
        freshness_s=freshness,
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
    sink = InProcessSink()
    virtual_bms: VirtualBms | AggregateBms
    profile: SyntheticInverterProfile | SyntheticAggregateProfile
    if settings.aggregate:
        profile = SyntheticAggregateProfile()
        virtual_bms = AggregateBms(
            registry,
            tuple(settings.aggregate.members),
            settings.aggregate.capacities,
            freshness,
            profile,
            sink,
        )
    else:
        assert settings.virtual_bms is not None
        profile = SyntheticInverterProfile()
        virtual_bms = VirtualBms(
            registry, settings.virtual_bms.source_device_id, profile, sink
        )
    if args.serve:
        publisher = Publisher(clock)
        events = _events(settings.events, run_id, clock)
        simulation = LiveSimulation(
            [(d.interface, d.profile) for d in settings.devices],
            clock,
            transport,
            registry,
            virtual_bms,
            profile,
            sink,
            publisher,
            args.permissions_for,
            EventRecorder(events.writer, run_id, clock),
        )
        _serve(simulation, publisher, events, args.port)
        return 0

    assert isinstance(clock, ManualClock)
    exchanges: list[dict[str, object]] = []

    def respond(second: int) -> None:
        decision, submitted = virtual_bms.respond()
        exchanges.append(
            {
                "second": second,
                "submitted": submitted,
                "decision": decision.model_dump(mode="json"),
            }
        )

    run_scenario(
        [(d.interface, d.profile) for d in settings.devices],
        clock,
        transport,
        registry,
        respond,
    )
    print(registry.snapshot().model_dump_json())
    composed = {}
    if isinstance(virtual_bms, AggregateBms):
        composed["aggregate"] = virtual_bms.view().model_dump(mode="json")
    print(
        json.dumps(
            {
                "event": "inverter_exchange",
                **composed,
                "exchanges": exchanges,
                "peer_received": [
                    asdict(profile.decode(payload)) for _, payload in sink.received
                ],
            }
        )
    )
    return 0


def _events(settings: EventSettings, run_id: str, clock: Clock) -> Events:
    store = EventStore(
        Path(settings.database), settings.max_rows, settings.max_age_s, clock.utc
    )
    writer = EventWriter(store)
    return Events(
        store=store,
        writer=writer,
        export=ExportPolicy(
            # Read from the environment so it never sits in a config file.
            credential=os.environ.get("GATEWAY_EXPORT_CREDENTIAL") or None,
            max_rows=settings.export_max_rows,
            max_bytes=settings.export_max_bytes,
            max_range_s=settings.export_max_range_s,
            requests_per_minute=settings.export_requests_per_minute,
        ),
        # A separate numbering space from the communication worker's events.
        audit=EventRecorder(writer, f"{run_id}-api", clock),
        clock=clock,
    )


def _serve(
    simulation: LiveSimulation, publisher: Publisher, events: Events, port: int
) -> None:
    stop = Event()
    simulation.tick()  # publish once before the first request can arrive
    threads = [
        Thread(target=simulation.run, args=(stop,), name="communication"),
        Thread(target=events.writer.run, args=(stop,), name="event-writer"),
    ]
    for thread in threads:
        thread.start()
    try:
        # Loopback only. LAN access would need its own review.
        uvicorn.run(
            create_app(publisher, events),
            host="127.0.0.1",
            port=port,
            workers=1,
            limit_concurrency=16,
            log_level="warning",
        )
    finally:
        stop.set()
        for thread in threads:
            thread.join(timeout=5)


if __name__ == "__main__":
    raise SystemExit(main())
