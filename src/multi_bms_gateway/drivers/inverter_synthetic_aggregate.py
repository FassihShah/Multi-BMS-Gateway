"""Synthetic aggregate reply v1. Carries only what the aggregate defines."""

import struct
from dataclasses import dataclass
from math import floor

from ..core.aggregation import AggregateDecision
from ..safety.evaluator import Direction

REPLY = 0x701
_LAYOUT = "<BHH"


@dataclass(frozen=True)
class AggregateReply:
    charge_permitted: bool
    discharge_permitted: bool
    charge_limit_a: float
    discharge_limit_a: float


class SyntheticAggregateProfile:
    profile_id = "synthetic-aggregate-v1"
    frame_id = REPLY

    def encode(self, decision: AggregateDecision) -> bytes | None:
        if not decision.may_reply:
            return None
        flags = int(decision.charge.permitted) | int(decision.discharge.permitted) << 1
        return struct.pack(
            _LAYOUT, flags, _limit(decision.charge), _limit(decision.discharge)
        )

    def decode(self, payload: bytes) -> AggregateReply:
        flags, charge, discharge = struct.unpack(_LAYOUT, payload)
        return AggregateReply(
            charge_permitted=bool(flags & 0b01),
            discharge_permitted=bool(flags & 0b10),
            charge_limit_a=charge / 10,
            discharge_limit_a=discharge / 10,
        )


def _limit(direction: Direction) -> int:
    # Round down so an encoded limit never exceeds the permitted one.
    if direction.limit_a is None:
        return 0
    return floor(direction.limit_a * 10 + 1e-9)
