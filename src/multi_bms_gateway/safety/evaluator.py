"""Deterministic decision for one battery from one coherent snapshot."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from ..core.models import (
    DeviceSnapshot,
    FieldState,
    Quality,
    RegistrySnapshot,
    SourceMode,
)


class SafetyState(StrEnum):
    INITIALIZING = "initializing"
    READY = "ready"
    DEGRADED = "degraded"
    FAULTED = "faulted"
    BLOCKED = "blocked"


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True)


class Direction(_Model):
    """`evidence_ok` means the answer rests on valid data, including a denial."""

    permitted: bool
    limit_a: float | None
    evidence_ok: bool
    reasons: tuple[str, ...]


class Decision(_Model):
    run_id: str
    source_device_id: str
    source_mode: str  # reported as received, even when the decision blocks it
    profile_id: str | None
    device_revision: int
    state: SafetyState
    voltage_v: float | None
    soc_pct: float | None
    charge: Direction
    discharge: Direction

    @property
    def may_reply(self) -> bool:
        return self.charge.evidence_ok or self.discharge.evidence_ok


# Measurements the synthetic exchange treats as critical for both directions.
_CRITICAL_MEASUREMENTS = ("voltage_v", "soc_pct")


def evaluate(snapshot: RegistrySnapshot, source_device_id: str) -> Decision:
    """Evaluate only the named source. No other device can substitute for it."""
    device = next(
        (d for d in snapshot.devices if d.device_id == source_device_id), None
    )
    if device is None:
        return _closed(snapshot, source_device_id, None, "source_unknown")
    if device.source_mode not in (SourceMode.SIMULATION, SourceMode.REPLAY):
        return _closed(snapshot, source_device_id, device, "mode_not_permitted")

    shared = [
        f"{name}_{device.field(name).quality}"
        for name in _CRITICAL_MEASUREMENTS
        if device.field(name).quality != Quality.VALID
    ]
    faults = device.field("faults")
    if faults.value:
        shared.append("native_fault")
    elif faults.quality != Quality.VALID:
        shared.append(f"faults_{faults.quality}")

    charge = _direction(device, "charge", shared)
    discharge = _direction(device, "discharge", shared)
    return Decision(
        run_id=snapshot.run_id,
        source_device_id=source_device_id,
        source_mode=device.source_mode,
        profile_id=device.profile_id,
        device_revision=device.revision,
        state=_state(device, charge, discharge),
        voltage_v=_valid_number(device, "voltage_v"),
        soc_pct=_valid_number(device, "soc_pct"),
        charge=charge,
        discharge=discharge,
    )


def _valid_number(device: DeviceSnapshot, name: str) -> float | None:
    state = device.field(name)
    if state.quality == Quality.VALID and isinstance(state.value, float):
        return state.value
    return None


def _direction(device: DeviceSnapshot, name: str, shared: list[str]) -> Direction:
    allowed: FieldState = device.field(f"{name}_allowed")
    limit = device.field(f"{name}_current_limit_a")
    reasons = list(shared)
    if allowed.quality != Quality.VALID:
        reasons.append(f"permission_{allowed.quality}")
    if limit.quality != Quality.VALID:
        reasons.append(f"limit_{limit.quality}")
    evidence_ok = not reasons
    if allowed.quality == Quality.VALID and allowed.value is not True:
        reasons.append("denied_by_battery")
    permitted = not reasons
    value = limit.value
    return Direction(
        permitted=permitted,
        limit_a=value if permitted and isinstance(value, float) else None,
        evidence_ok=evidence_ok,
        reasons=tuple(reasons),
    )


def _state(
    device: DeviceSnapshot, charge: Direction, discharge: Direction
) -> SafetyState:
    if device.field("faults").value:
        return SafetyState.FAULTED
    if device.received_at is None:
        return SafetyState.INITIALIZING
    if charge.evidence_ok and discharge.evidence_ok:
        return SafetyState.READY
    return SafetyState.DEGRADED


def _closed(
    snapshot: RegistrySnapshot,
    source_device_id: str,
    device: DeviceSnapshot | None,
    reason: str,
) -> Decision:
    withheld = Direction(
        permitted=False, limit_a=None, evidence_ok=False, reasons=(reason,)
    )
    return Decision(
        run_id=snapshot.run_id,
        source_device_id=source_device_id,
        source_mode=device.source_mode if device else SourceMode.SIMULATION,
        profile_id=device.profile_id if device else None,
        device_revision=device.revision if device else 0,
        state=SafetyState.BLOCKED,
        voltage_v=None,
        soc_pct=None,
        charge=withheld,
        discharge=withheld,
    )
