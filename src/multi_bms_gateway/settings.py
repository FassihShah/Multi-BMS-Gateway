from pathlib import Path
from typing import Annotated, Literal, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .drivers import BATTERY_DRIVERS

_STRICT = ConfigDict(
    extra="forbid", frozen=True, strict=True, hide_input_in_errors=True
)


class DeviceSettings(BaseModel):
    model_config = _STRICT

    device_id: str = Field(min_length=1)
    interface: str = Field(pattern=r"^sim-[a-z0-9-]+$")
    profile: str

    @field_validator("profile")
    @classmethod
    def registered(cls, profile: str) -> str:
        if profile not in BATTERY_DRIVERS:
            raise ValueError("no synthetic driver is registered for this profile")
        return profile


class FreshnessSettings(BaseModel):
    """Test-only windows for synthetic data. Not hardware limits."""

    model_config = _STRICT

    measurement: float = Field(gt=0, le=60, allow_inf_nan=False)
    permission: float = Field(gt=0, le=60, allow_inf_nan=False)


class VirtualBmsSettings(BaseModel):
    model_config = _STRICT

    source_device_id: str
    profile: Literal["synthetic-inverter-v1"]


class AggregateSettings(BaseModel):
    """Fixed synthetic membership. Capacities are fixture values, not ratings."""

    model_config = _STRICT

    members: list[str] = Field(min_length=2, max_length=8)
    capacities: dict[str, Annotated[float, Field(gt=0, allow_inf_nan=False)]]
    profile: Literal["synthetic-aggregate-v1"]


class EventSettings(BaseModel):
    """Test values. Retention and export limits await the technical lead."""

    model_config = _STRICT

    database: str = Field(default="var/events.sqlite3", min_length=1)
    max_rows: int = Field(default=10_000, ge=1, le=1_000_000)
    max_age_s: float = Field(default=604_800, gt=0, allow_inf_nan=False)
    export_max_rows: int = Field(default=1_000, ge=1, le=10_000)
    export_max_bytes: int = Field(default=1_048_576, ge=1_024, le=10_485_760)
    export_max_range_s: float = Field(default=86_400, gt=0, allow_inf_nan=False)
    export_requests_per_minute: int = Field(default=10, ge=1, le=600)


class SimulationSettings(BaseModel):
    model_config = _STRICT

    mode: Literal["simulation"]
    source: Literal["synthetic"]
    profile: Literal["synthetic-demo"]
    destination: Literal["in-process"]
    freshness_s: FreshnessSettings
    devices: list[DeviceSettings] = Field(min_length=1, max_length=8)
    # Exactly one of these feeds the synthetic inverter.
    virtual_bms: VirtualBmsSettings | None = None
    aggregate: AggregateSettings | None = None
    events: EventSettings = Field(default_factory=EventSettings)

    @model_validator(mode="after")
    def unique_identities(self) -> Self:
        if len({d.device_id for d in self.devices}) != len(self.devices):
            raise ValueError("device_id values must be unique")
        if len({d.interface for d in self.devices}) != len(self.devices):
            raise ValueError("interface values must be unique")
        known = {d.device_id for d in self.devices}
        if (self.virtual_bms is None) == (self.aggregate is None):
            raise ValueError("configure exactly one of virtual_bms and aggregate")
        if self.virtual_bms and self.virtual_bms.source_device_id not in known:
            raise ValueError("virtual_bms source is not a configured device")
        if self.aggregate:
            members = set(self.aggregate.members)
            if len(members) != len(self.aggregate.members) or not members <= known:
                raise ValueError(
                    "aggregate members must be distinct configured devices"
                )
            if not set(self.aggregate.capacities) <= members:
                raise ValueError("capacities may name only aggregate members")
        return self

    @classmethod
    def load(cls, path: Path) -> Self:
        with path.open(encoding="utf-8") as source:
            return cls.model_validate(yaml.safe_load(source))
