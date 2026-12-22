from typing import Protocol

from ..core.aggregation import AggregateDecision
from ..core.models import Decoded, Frame
from ..safety.evaluator import Decision


class BatteryDriver(Protocol):
    profile_id: str
    supported_fields: frozenset[str]

    def decode(self, frame: Frame) -> Decoded: ...


class InverterProfile(Protocol):
    profile_id: str
    frame_id: int

    def encode(self, decision: Decision) -> bytes | None: ...


class AggregateProfile(Protocol):
    profile_id: str
    frame_id: int

    def encode(self, decision: AggregateDecision) -> bytes | None: ...
