from typing import Protocol

from ..core.models import Decoded, Frame


class BatteryDriver(Protocol):
    profile_id: str
    supported_fields: frozenset[str]

    def decode(self, frame: Frame) -> Decoded: ...
