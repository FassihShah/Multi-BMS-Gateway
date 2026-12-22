"""Test-only fixed-membership composition. No physical system may use these rules."""

from collections.abc import Mapping

from pydantic import BaseModel, ConfigDict

from ..safety.evaluator import Direction, SafetyState
from .models import (
    DeviceSnapshot,
    FieldGroup,
    Quality,
    RegistrySnapshot,
    SourceMode,
    field_group,
)

ASSUMPTIONS = (
    "test-only fixed membership",
    "SoC is weighted by fixture capacity and is diagnostic only",
    "each current limit is the minimum of the members' limits",
    "voltage and other metrics are not defined for the aggregate",
)


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True)


class AggregateDecision(_Model):
    """What the output gate rechecks. Holds nothing that changes with time alone."""

    run_id: str
    source_mode: str
    members: tuple[str, ...]
    member_revisions: tuple[int, ...]
    state: SafetyState
    charge: Direction
    discharge: Direction

    @property
    def device_revision(self) -> int:
        return sum(self.member_revisions)

    @property
    def may_reply(self) -> bool:
        return self.charge.evidence_ok or self.discharge.evidence_ok


class Aggregate(_Model):
    decision: AggregateDecision
    soc_pct: float | None
    # Seconds until the oldest evidence behind each permitted direction expires.
    charge_expires_in_s: float | None
    discharge_expires_in_s: float | None
    assumptions: tuple[str, ...] = ASSUMPTIONS


def aggregate(
    snapshot: RegistrySnapshot,
    members: tuple[str, ...],
    capacities: Mapping[str, float],
    freshness_s: Mapping[FieldGroup, float],
) -> Aggregate:
    """Compose one snapshot. A member is never dropped or replaced."""
    by_id = {d.device_id: d for d in snapshot.devices}
    devices = [by_id[m] for m in members if m in by_id]
    complete = len(devices) == len(members) and len(members) > 1
    simulated = all(d.source_mode == SourceMode.SIMULATION for d in devices)

    shared: list[str] = []
    if not complete:
        shared.append("membership_incomplete")
    if not simulated:
        shared.append("mode_not_permitted")
    faulted = False
    for device in devices:
        for name in ("voltage_v", "soc_pct"):
            quality = device.field(name).quality
            if quality != Quality.VALID:
                shared.append(f"{device.device_id}:{name}_{quality}")
        faults = device.field("faults")
        if faults.value:
            faulted = True
            shared.append(f"{device.device_id}:native_fault")
        elif faults.quality != Quality.VALID:
            shared.append(f"{device.device_id}:faults_{faults.quality}")

    charge = _direction(devices, "charge", shared)
    discharge = _direction(devices, "discharge", shared)
    if not complete or not simulated:
        state = SafetyState.BLOCKED
    elif faulted:
        state = SafetyState.FAULTED
    elif all(d.received_at is None for d in devices):
        state = SafetyState.INITIALIZING
    elif charge.evidence_ok and discharge.evidence_ok:
        state = SafetyState.READY
    else:
        state = SafetyState.DEGRADED

    return Aggregate(
        decision=AggregateDecision(
            run_id=snapshot.run_id,
            source_mode=SourceMode.SIMULATION
            if simulated
            else next(d.source_mode for d in devices if d.source_mode != "simulation"),
            members=members,
            member_revisions=tuple(d.revision for d in devices),
            state=state,
            charge=charge,
            discharge=discharge,
        ),
        soc_pct=_weighted_soc(devices, capacities) if complete and simulated else None,
        charge_expires_in_s=_expires_in(devices, "charge", charge, freshness_s),
        discharge_expires_in_s=_expires_in(
            devices, "discharge", discharge, freshness_s
        ),
    )


def _direction(
    devices: list[DeviceSnapshot], name: str, shared: list[str]
) -> Direction:
    reasons = list(shared)
    denials: list[str] = []
    limits: list[float] = []
    for device in devices:
        allowed = device.field(f"{name}_allowed")
        limit = device.field(f"{name}_current_limit_a")
        if allowed.quality != Quality.VALID:
            reasons.append(f"{device.device_id}:permission_{allowed.quality}")
        elif allowed.value is not True:
            denials.append(f"{device.device_id}:denied_by_battery")
        if limit.quality == Quality.VALID and isinstance(limit.value, float):
            limits.append(limit.value)
        else:
            reasons.append(f"{device.device_id}:limit_{limit.quality}")
    evidence_ok = not reasons
    permitted = evidence_ok and not denials
    return Direction(
        permitted=permitted,
        limit_a=min(limits) if permitted else None,
        evidence_ok=evidence_ok,
        reasons=tuple(reasons + denials),
    )


def _weighted_soc(
    devices: list[DeviceSnapshot], capacities: Mapping[str, float]
) -> float | None:
    total = weighted = 0.0
    for device in devices:
        soc = device.field("soc_pct")
        capacity = capacities.get(device.device_id)
        if capacity is None or capacity <= 0 or soc.quality != Quality.VALID:
            return None
        assert isinstance(soc.value, float)
        total += capacity
        weighted += capacity * soc.value
    return weighted / total


def _expires_in(
    devices: list[DeviceSnapshot],
    name: str,
    direction: Direction,
    freshness_s: Mapping[FieldGroup, float],
) -> float | None:
    if not direction.permitted:
        return None
    fields = (
        "voltage_v",
        "soc_pct",
        "faults",
        f"{name}_allowed",
        f"{name}_current_limit_a",
    )
    return min(
        freshness_s[field_group(f)] - age
        for device in devices
        for f in fields
        if (age := device.field(f).age_s) is not None
    )
