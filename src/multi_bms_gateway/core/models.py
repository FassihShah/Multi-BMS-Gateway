"""Typed contracts shared by drivers, the registry and diagnostics."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict


class SourceMode(StrEnum):
    SIMULATION = "simulation"
    REPLAY = "replay"  # output is confined to a test sink


class Quality(StrEnum):
    VALID = "valid"
    STALE = "stale"
    MISSING = "missing"
    INVALID = "invalid"
    UNSUPPORTED = "unsupported"


class Health(StrEnum):
    INITIALIZING = "initializing"
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    STALE = "stale"
    FAULTED = "faulted"


class FieldGroup(StrEnum):
    MEASUREMENT = "measurement"
    PERMISSION = "permission"


FIELD_UNITS: dict[str, str | None] = {
    "voltage_v": "V",
    "current_a": "A",
    "temperature_c": "degC",
    "min_temperature_c": "degC",
    "max_temperature_c": "degC",
    "soc_pct": "%",
    "soh_pct": "%",
    "charge_current_limit_a": "A",
    "discharge_current_limit_a": "A",
    "charge_voltage_limit_v": "V",
    "discharge_voltage_limit_v": "V",
    "charge_allowed": None,
    "discharge_allowed": None,
    "operating_status": None,
    "faults": None,
}

# Fields that expire on the permission window; all others are measurements.
PERMISSION_FIELDS = frozenset(
    {
        "charge_current_limit_a",
        "discharge_current_limit_a",
        "charge_voltage_limit_v",
        "discharge_voltage_limit_v",
        "charge_allowed",
        "discharge_allowed",
        "faults",
    }
)


def field_group(name: str) -> FieldGroup:
    if name in PERMISSION_FIELDS:
        return FieldGroup.PERMISSION
    return FieldGroup.MEASUREMENT


@dataclass(frozen=True)
class Frame:
    """A received frame. The envelope is stamped by the transport, not the payload."""

    run_id: str
    interface: str
    source_mode: SourceMode
    frame_id: int
    payload: bytes
    sequence: int
    received_at: datetime
    received_at_monotonic: float


@dataclass(frozen=True)
class Fault:
    category: Literal["temperature", "communication"]
    native_code: str


FieldValue = float | bool | str | tuple[Fault, ...]


@dataclass(frozen=True)
class Decoded:
    """What one frame says. `invalid` names fields the frame made suspect."""

    values: dict[str, FieldValue]
    invalid: frozenset[str] = frozenset()
    reason: str | None = None


class _Snapshot(BaseModel):
    model_config = ConfigDict(frozen=True)


class FaultRecord(_Snapshot):
    category: str
    native_code: str
    severity: str | None
    origin: str
    reported_at: datetime


class FieldState(_Snapshot):
    value: float | bool | str | tuple[FaultRecord, ...] | None
    unit: str | None
    quality: Quality
    updated_at: datetime | None
    age_s: float | None


class DeviceSnapshot(_Snapshot):
    device_id: str
    interface: str
    profile_id: str
    source_mode: SourceMode
    manufacturer: str | None
    model: str | None
    firmware: str | None
    health: Health
    received_at: datetime | None
    revision: int
    fields: tuple[tuple[str, FieldState], ...]

    def field(self, name: str) -> FieldState:
        return dict(self.fields)[name]


class Rejection(_Snapshot):
    interface: str
    frame_id: int
    reason: str
    received_at: datetime


class RegistrySnapshot(_Snapshot):
    run_id: str
    revision: int
    taken_at: datetime
    devices: tuple[DeviceSnapshot, ...]
    rejections: tuple[Rejection, ...]

    def device(self, device_id: str) -> DeviceSnapshot:
        return next(d for d in self.devices if d.device_id == device_id)
