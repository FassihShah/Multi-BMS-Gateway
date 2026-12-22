"""Replay of a described trace into the test sink, on the trace's own clock."""

import json
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path
from typing import Annotated, Any, Literal, Self
from uuid import uuid4

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from ..core.clock import ManualClock
from ..core.models import FieldGroup, Frame, SourceMode
from ..core.registry import DeviceBinding, Registry
from ..core.virtual_bms import VirtualBms
from ..drivers import BATTERY_DRIVERS
from ..drivers.inverter_synthetic import SyntheticInverterProfile
from ..interfaces.inverter_sink import InProcessSink

MAX_BYTES = 1_048_576
MAX_FRAMES = 10_000
_STRICT = ConfigDict(extra="forbid", strict=True, frozen=True)
_Text = Annotated[str, Field(min_length=1, max_length=200)]
_Seconds = Annotated[float, Field(ge=0, le=86_400, allow_inf_nan=False)]


class ReplayRejected(Exception):
    pass


class Rights(BaseModel):
    """Who allowed this trace to be replayed, and where that is written down."""

    model_config = _STRICT

    granted_by: _Text
    reference: _Text


class ReplayDevice(BaseModel):
    model_config = _STRICT

    device_id: _Text
    interface: _Text
    profile: _Text

    @model_validator(mode="after")
    def known_profile(self) -> Self:
        if self.profile not in BATTERY_DRIVERS:
            raise ValueError(f"unknown profile: {self.profile}")
        return self


class Freshness(BaseModel):
    model_config = _STRICT

    measurement: Annotated[float, Field(gt=0, allow_inf_nan=False)]
    permission: Annotated[float, Field(gt=0, allow_inf_nan=False)]


class Manifest(BaseModel):
    model_config = _STRICT

    fixture_id: _Text
    origin: Literal["artificial", "recorded"]
    rights: Rights
    trace: _Text
    trace_sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    start_utc: _Text
    end_s: _Seconds
    freshness_s: Freshness
    devices: list[ReplayDevice] = Field(min_length=1, max_length=8)
    source_device_id: _Text

    @model_validator(mode="after")
    def associations(self) -> Self:
        ids = [d.device_id for d in self.devices]
        interfaces = [d.interface for d in self.devices]
        if len(set(ids)) != len(ids) or len(set(interfaces)) != len(interfaces):
            raise ValueError("device identities and interfaces must be unique")
        if self.source_device_id not in ids:
            raise ValueError("source_device_id is not a listed device")
        if datetime.fromisoformat(self.start_utc).tzinfo is None:
            raise ValueError("start_utc needs a time zone")
        return self


class TraceFrame(BaseModel):
    model_config = _STRICT

    t: _Seconds
    interface: _Text
    frame_id: Annotated[int, Field(ge=0, le=0x1FFFFFFF)]
    data: Annotated[str, Field(pattern=r"^([0-9a-fA-F]{2}){0,8}$")]


def load(path: Path) -> tuple[Manifest, list[TraceFrame]]:
    """Check the whole fixture before anything is replayed."""
    try:
        manifest = Manifest.model_validate(yaml.safe_load(_read(path)))
        name = Path(manifest.trace)
        if name.name != manifest.trace:
            raise ReplayRejected("trace must be a file beside its manifest")
        text = _read(path.parent / name)
        # Hashed with LF endings so a checkout cannot change the identity.
        if sha256(text.encode()).hexdigest() != manifest.trace_sha256:
            raise ReplayRejected("trace does not match trace_sha256")
        lines = [line for line in text.splitlines() if line.strip()]
        if not 0 < len(lines) <= MAX_FRAMES:
            raise ReplayRejected("trace is empty or has too many frames")
        frames = [TraceFrame.model_validate(json.loads(line)) for line in lines]
    except (OSError, ValueError, yaml.YAMLError, ValidationError) as error:
        raise ReplayRejected(str(error)) from error

    interfaces = {d.interface for d in manifest.devices}
    previous = 0.0
    for number, frame in enumerate(frames, 1):
        if frame.interface not in interfaces:
            raise ReplayRejected(f"line {number}: interface has no device")
        if frame.t < previous:
            raise ReplayRejected(f"line {number}: time goes backwards")
        previous = frame.t
    if manifest.end_s < previous:
        raise ReplayRejected("end_s is before the last frame")
    return manifest, frames


def replay(path: Path) -> list[dict[str, Any]]:
    """Return one record per trace instant, then the final state and replies.

    Only the header's run_id differs between runs of the same fixture.
    """
    manifest, frames = load(path)
    run_id = uuid4().hex
    start = datetime.fromisoformat(manifest.start_utc).astimezone(UTC)
    clock = ManualClock(utc_now=start)
    registry = Registry(
        run_id=run_id,
        source_mode=SourceMode.REPLAY,
        bindings=[
            DeviceBinding(d.device_id, d.interface, BATTERY_DRIVERS[d.profile])
            for d in manifest.devices
        ],
        freshness_s={
            FieldGroup.MEASUREMENT: manifest.freshness_s.measurement,
            FieldGroup.PERMISSION: manifest.freshness_s.permission,
        },
        clock=clock,
    )
    sink = InProcessSink()
    profile = SyntheticInverterProfile()
    virtual_bms = VirtualBms(registry, manifest.source_device_id, profile, sink)

    records: list[dict[str, Any]] = [
        {
            "event": "replay_started",
            "mode": "replay",
            "destination": "in-process",
            "fixture_id": manifest.fixture_id,
            "origin": manifest.origin,
            "run_id": run_id,
        }
    ]
    instants = sorted({f.t for f in frames} | {manifest.end_s})
    sequence = 0
    for instant in instants:
        clock.monotonic_now = instant
        clock.utc_now = start + timedelta(seconds=instant)
        for item in (f for f in frames if f.t == instant):
            sequence += 1
            # Provenance is assigned here; the trace cannot declare its own.
            registry.ingest(
                Frame(
                    run_id=run_id,
                    interface=item.interface,
                    source_mode=SourceMode.REPLAY,
                    frame_id=item.frame_id,
                    payload=bytes.fromhex(item.data),
                    sequence=sequence,
                    received_at=clock.utc_now,
                    received_at_monotonic=instant,
                )
            )
        decision, submitted = virtual_bms.respond()
        records.append(
            {
                "event": "decision",
                "t": instant,
                "submitted": submitted,
                "decision": decision.model_dump(mode="json", exclude={"run_id"}),
            }
        )
    snapshot = registry.snapshot()
    records.append(
        {
            "event": "replay_finished",
            "snapshot": snapshot.model_dump(mode="json", exclude={"run_id"}),
            "peer_received": [
                asdict(profile.decode(payload)) for _, payload in sink.received
            ],
        }
    )
    return records


def _read(path: Path) -> str:
    with path.open("rb") as file:
        content = file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise ReplayRejected(f"{path.name} is too large")
    return content.decode("utf-8").replace("\r\n", "\n")
