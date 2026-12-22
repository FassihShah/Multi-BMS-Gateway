from pathlib import Path
from typing import Literal, Self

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


class SimulationSettings(BaseModel):
    model_config = _STRICT

    mode: Literal["simulation"]
    source: Literal["synthetic"]
    profile: Literal["synthetic-demo"]
    destination: Literal["in-process"]
    freshness_s: FreshnessSettings
    devices: list[DeviceSettings] = Field(min_length=1, max_length=8)
    virtual_bms: VirtualBmsSettings

    @model_validator(mode="after")
    def unique_identities(self) -> Self:
        if len({d.device_id for d in self.devices}) != len(self.devices):
            raise ValueError("device_id values must be unique")
        if len({d.interface for d in self.devices}) != len(self.devices):
            raise ValueError("interface values must be unique")
        if self.virtual_bms.source_device_id not in {d.device_id for d in self.devices}:
            raise ValueError("virtual_bms source is not a configured device")
        return self

    @classmethod
    def load(cls, path: Path) -> Self:
        with path.open(encoding="utf-8") as source:
            return cls.model_validate(yaml.safe_load(source))
