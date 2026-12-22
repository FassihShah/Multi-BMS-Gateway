import struct
from datetime import UTC, datetime

from multi_bms_gateway.core.clock import ManualClock
from multi_bms_gateway.core.models import FieldGroup, SourceMode
from multi_bms_gateway.core.registry import DeviceBinding, Registry
from multi_bms_gateway.drivers import BATTERY_DRIVERS
from multi_bms_gateway.interfaces.simulated import SimulationTransport

WINDOWS = {FieldGroup.MEASUREMENT: 2.0, FieldGroup.PERMISSION: 2.0}


class Rig:
    def __init__(self, *devices: tuple[str, str, str]) -> None:
        self.clock = ManualClock(utc_now=datetime(2030, 1, 1, tzinfo=UTC))
        self.transport = SimulationTransport("run", self.clock)
        self.registry = Registry(
            "run",
            SourceMode.SIMULATION,
            [DeviceBinding(i, n, BATTERY_DRIVERS[p]) for i, n, p in devices],
            WINDOWS,
            self.clock,
        )

    def send(self, interface: str, frame_id: int, payload: bytes) -> None:
        self.transport.inject(interface, frame_id, payload)
        frame = self.transport.receive()
        assert frame is not None
        self.registry.ingest(frame)


def a_measurement(volts_x10: int = 512, soc_x10: int = 800) -> bytes:
    return struct.pack("<HH", volts_x10, soc_x10)


def a_permission(
    permits: int = 0b01, faults: int = 0b01, charge: int = 120, discharge: int = 80
) -> bytes:
    return struct.pack("<BBHH", permits, faults, charge, discharge)
