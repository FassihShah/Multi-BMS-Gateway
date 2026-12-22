"""Scripted demonstration on a manual clock."""

import struct
from collections.abc import Callable, Iterable
from datetime import timedelta

from ..core.clock import ManualClock
from ..core.registry import Registry
from ..interfaces.simulated import SimulationTransport

Emit = Callable[[SimulationTransport, str], None]


def _a_measurements(transport: SimulationTransport, interface: str) -> None:
    transport.inject(interface, 0x501, struct.pack("<HH", 512, 800))


def _a_permissions(transport: SimulationTransport, interface: str) -> None:
    transport.inject(interface, 0x502, struct.pack("<BBHH", 0b11, 0, 120, 80))


def _b_measurements(transport: SimulationTransport, interface: str) -> None:
    transport.inject(interface, 0x611, struct.pack(">BH", 55, 4980))


def _b_permissions(transport: SimulationTransport, interface: str) -> None:
    transport.inject(interface, 0x612, bytes((10, 6, 0, 1, 1)))


EMITTERS: dict[str, tuple[Emit, Emit]] = {
    "synthetic-a-v1": (_a_measurements, _a_permissions),
    "synthetic-b-v1": (_b_measurements, _b_permissions),
}


def run_scenario(
    devices: Iterable[tuple[str, str]],
    clock: ManualClock,
    transport: SimulationTransport,
    registry: Registry,
    after_ingest: Callable[[int], None] = lambda second: None,
) -> None:
    """Emit everything once, then refresh only measurements for three seconds.

    `devices` holds (interface, profile) pairs.
    """
    bound = list(devices)
    for second in range(4):
        if second:
            clock.monotonic_now += 1.0
            clock.utc_now += timedelta(seconds=1)
        for interface, profile in bound:
            measurements, permissions = EMITTERS[profile]
            measurements(transport, interface)
            if second == 0:
                permissions(transport, interface)
        while (frame := transport.receive()) is not None:
            registry.ingest(frame)
        after_ingest(second)
