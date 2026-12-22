"""Sole owner and writer of per-device state."""

from collections import deque
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from threading import Lock

from ..drivers.base import BatteryDriver
from .clock import Clock
from .models import (
    FIELD_UNITS,
    DeviceSnapshot,
    Fault,
    FaultRecord,
    FieldGroup,
    FieldState,
    FieldValue,
    Frame,
    Health,
    Quality,
    RegistrySnapshot,
    Rejection,
    SourceMode,
    field_group,
)


@dataclass(frozen=True)
class DeviceBinding:
    device_id: str
    interface: str
    driver: BatteryDriver


@dataclass
class _Field:
    value: FieldValue | None = None
    sequence: int = -1
    invalid: bool = False
    updated_at: datetime | None = None
    updated_at_monotonic: float | None = None


@dataclass
class _Device:
    binding: DeviceBinding
    fields: dict[str, _Field] = field(default_factory=dict)
    received_at: datetime | None = None
    revision: int = 0


class Registry:
    def __init__(
        self,
        run_id: str,
        source_mode: SourceMode,
        bindings: Iterable[DeviceBinding],
        freshness_s: Mapping[FieldGroup, float],
        clock: Clock,
        max_rejections: int = 100,
    ) -> None:
        self._run_id = run_id
        self._source_mode = source_mode
        self._freshness_s = dict(freshness_s)
        self._clock = clock
        self._lock = Lock()
        self._revision = 0
        self._rejections: deque[Rejection] = deque(maxlen=max_rejections)
        self._by_interface: dict[str, _Device] = {}
        device_ids: set[str] = set()
        for binding in bindings:
            if binding.device_id in device_ids:
                raise ValueError(f"duplicate device_id: {binding.device_id}")
            if binding.interface in self._by_interface:
                raise ValueError(f"duplicate interface: {binding.interface}")
            device_ids.add(binding.device_id)
            self._by_interface[binding.interface] = _Device(binding)

    def ingest(self, frame: Frame) -> None:
        """Route by configured interface, decode, then apply one frame atomically."""
        with self._lock:
            device = self._by_interface.get(frame.interface)
            if frame.run_id != self._run_id:
                self._reject(frame, "wrong_run")
            elif frame.source_mode != self._source_mode:
                self._reject(frame, "wrong_source_mode")
            elif device is None:
                self._reject(frame, "unknown_interface")
            else:
                self._apply(device, frame)

    def _apply(self, device: _Device, frame: Frame) -> None:
        decoded = device.binding.driver.decode(frame)
        if decoded.reason is not None:
            self._reject(frame, decoded.reason)
        changed = False
        superseded = False
        for name in decoded.values.keys() | decoded.invalid:
            state = device.fields.setdefault(name, _Field())
            if frame.sequence <= state.sequence:
                superseded = True
                continue
            state.sequence = frame.sequence
            changed = True
            if name in decoded.invalid:
                # Keep the last good value and its time for diagnosis.
                state.invalid = True
                continue
            state.value = decoded.values[name]
            state.invalid = False
            state.updated_at = frame.received_at
            state.updated_at_monotonic = frame.received_at_monotonic
        if superseded:
            self._reject(frame, "superseded")
        if changed:
            self._revision += 1
            device.revision += 1
            if decoded.values:
                device.received_at = frame.received_at

    def link_lost(self, interface: str) -> None:
        """Distrust all of a source's evidence until newer frames replace it.

        Last good values stay visible for diagnosis. Fields never received stay
        missing.
        """
        with self._lock:
            device = self._by_interface.get(interface)
            if device is None or not device.fields:
                return
            for state in device.fields.values():
                state.invalid = True
            self._revision += 1
            device.revision += 1

    def _reject(self, frame: Frame, reason: str) -> None:
        self._rejections.append(
            Rejection(
                interface=frame.interface,
                frame_id=frame.frame_id,
                reason=reason,
                received_at=frame.received_at,
            )
        )

    def snapshot(self) -> RegistrySnapshot:
        with self._lock:
            now = self._clock.monotonic()
            return RegistrySnapshot(
                run_id=self._run_id,
                revision=self._revision,
                taken_at=self._clock.utc(),
                devices=tuple(
                    self._device_snapshot(device, now)
                    for device in sorted(
                        self._by_interface.values(),
                        key=lambda d: d.binding.device_id,
                    )
                ),
                rejections=tuple(self._rejections),
            )

    def _device_snapshot(self, device: _Device, now: float) -> DeviceSnapshot:
        binding = device.binding
        fields = {name: self._field_state(device, name, now) for name in FIELD_UNITS}
        return DeviceSnapshot(
            device_id=binding.device_id,
            interface=binding.interface,
            profile_id=binding.driver.profile_id,
            source_mode=self._source_mode,
            manufacturer=None,
            model=None,
            firmware=None,
            health=_health(
                [fields[name] for name in binding.driver.supported_fields]
                + [fields["faults"]],
                fields["faults"],
            ),
            received_at=device.received_at,
            revision=device.revision,
            fields=tuple(fields.items()),
        )

    def _field_state(self, device: _Device, name: str, now: float) -> FieldState:
        unit = FIELD_UNITS[name]
        if name not in device.binding.driver.supported_fields:
            return FieldState(
                value=None,
                unit=unit,
                quality=Quality.UNSUPPORTED,
                updated_at=None,
                age_s=None,
            )
        state = device.fields.get(name, _Field())
        age = None
        if state.updated_at_monotonic is not None:
            age = now - state.updated_at_monotonic
        if state.invalid:
            quality = Quality.INVALID
        elif age is None:
            quality = Quality.MISSING
        elif age >= self._freshness_s[field_group(name)]:
            quality = Quality.STALE
        else:
            quality = Quality.VALID
        value = state.value
        return FieldState(
            value=_fault_records(value, device.binding.device_id, state.updated_at)
            if isinstance(value, tuple)
            else value,
            unit=unit,
            quality=quality,
            updated_at=state.updated_at,
            age_s=age,
        )


def _fault_records(
    faults: tuple[Fault, ...], origin: str, reported_at: datetime | None
) -> tuple[FaultRecord, ...]:
    assert reported_at is not None
    return tuple(
        FaultRecord(
            category=fault.category,
            native_code=fault.native_code,
            severity=None,
            origin=origin,
            reported_at=reported_at,
        )
        for fault in faults
    )


def _health(supported: list[FieldState], faults: FieldState) -> Health:
    qualities = {state.quality for state in supported}
    # A reported fault stays visible as faulted even after it goes stale.
    if faults.value:
        return Health.FAULTED
    if Quality.INVALID in qualities:
        return Health.DEGRADED
    if qualities == {Quality.MISSING}:
        return Health.INITIALIZING
    if Quality.MISSING in qualities:
        return Health.DEGRADED
    if qualities == {Quality.STALE}:
        return Health.STALE
    if Quality.STALE in qualities:
        return Health.DEGRADED
    return Health.HEALTHY
