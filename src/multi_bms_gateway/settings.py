from pathlib import Path
from typing import Literal, Self

import yaml
from pydantic import BaseModel, ConfigDict


class SimulationSettings(BaseModel):
    model_config = ConfigDict(
        extra="forbid", frozen=True, strict=True, hide_input_in_errors=True
    )

    mode: Literal["simulation"]
    source: Literal["synthetic"]
    profile: Literal["synthetic-demo"]
    destination: Literal["in-process"]

    @classmethod
    def load(cls, path: Path) -> Self:
        with path.open(encoding="utf-8") as source:
            return cls.model_validate(yaml.safe_load(source))
