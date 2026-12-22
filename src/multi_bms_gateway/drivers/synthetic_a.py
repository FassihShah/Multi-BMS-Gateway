"""Synthetic profile A v1. Artificial layout with no manufacturer meaning."""

import struct

from ..core.models import Decoded, Fault, Frame

MEASUREMENTS = 0x501
PERMISSIONS = 0x502

_MEASUREMENT_FIELDS = frozenset({"voltage_v", "soc_pct"})
_PERMISSION_FIELDS = frozenset(
    {
        "charge_allowed",
        "discharge_allowed",
        "charge_current_limit_a",
        "discharge_current_limit_a",
        "faults",
    }
)


class SyntheticADriver:
    profile_id = "synthetic-a-v1"
    supported_fields = _MEASUREMENT_FIELDS | _PERMISSION_FIELDS

    def decode(self, frame: Frame) -> Decoded:
        if frame.frame_id == MEASUREMENTS:
            return self._measurements(frame.payload)
        if frame.frame_id == PERMISSIONS:
            return self._permissions(frame.payload)
        return Decoded({}, reason="unsupported_message")

    def _measurements(self, payload: bytes) -> Decoded:
        if len(payload) != 4:
            return Decoded({}, _MEASUREMENT_FIELDS, "bad_length")
        voltage, soc = struct.unpack("<HH", payload)
        if soc > 1000:
            return Decoded({}, _MEASUREMENT_FIELDS, "out_of_range")
        return Decoded({"voltage_v": voltage / 10, "soc_pct": soc / 10})

    def _permissions(self, payload: bytes) -> Decoded:
        if len(payload) != 6:
            return Decoded({}, _PERMISSION_FIELDS, "bad_length")
        permits, faults, charge, discharge = struct.unpack("<BBHH", payload)
        if permits & ~0b11 or faults & ~0b11:
            return Decoded({}, _PERMISSION_FIELDS, "reserved_bits")
        active: list[Fault] = []
        if faults & 0b01:
            active.append(Fault("temperature", "bit0"))
        if faults & 0b10:
            active.append(Fault("communication", "bit1"))
        return Decoded(
            {
                "charge_allowed": bool(permits & 0b01),
                "discharge_allowed": bool(permits & 0b10),
                "charge_current_limit_a": charge / 10,
                "discharge_current_limit_a": discharge / 10,
                "faults": tuple(active),
            }
        )
