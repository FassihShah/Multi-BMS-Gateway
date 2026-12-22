"""Synthetic inverter profile v1. Artificial layout with no manufacturer meaning."""

import struct
from dataclasses import dataclass
from math import floor

from ..safety.evaluator import Decision, Direction

REPLY = 0x700
_LAYOUT = "<BHHHH"


@dataclass(frozen=True)
class Reply:
    charge_permitted: bool
    discharge_permitted: bool
    voltage_v: float
    soc_pct: float
    charge_limit_a: float
    discharge_limit_a: float


class SyntheticInverterProfile:
    profile_id = "synthetic-inverter-v1"
    frame_id = REPLY

    def encode(self, decision: Decision) -> bytes | None:
        """Return nothing when there is no valid evidence to report."""
        if not decision.may_reply:
            return None
        if decision.voltage_v is None or decision.soc_pct is None:
            return None
        flags = int(decision.charge.permitted) | int(decision.discharge.permitted) << 1
        return struct.pack(
            _LAYOUT,
            flags,
            round(decision.voltage_v * 10),
            round(decision.soc_pct * 10),
            _limit(decision.charge),
            _limit(decision.discharge),
        )

    def decode(self, payload: bytes) -> Reply:
        """Used by the synthetic peer."""
        flags, voltage, soc, charge, discharge = struct.unpack(_LAYOUT, payload)
        return Reply(
            charge_permitted=bool(flags & 0b01),
            discharge_permitted=bool(flags & 0b10),
            voltage_v=voltage / 10,
            soc_pct=soc / 10,
            charge_limit_a=charge / 10,
            discharge_limit_a=discharge / 10,
        )


def _limit(direction: Direction) -> int:
    # Round down so an encoded limit never exceeds the permitted one.
    if direction.limit_a is None:
        return 0
    return floor(direction.limit_a * 10 + 1e-9)
