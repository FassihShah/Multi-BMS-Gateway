"""Synthetic profile B v1. Artificial layout with no manufacturer meaning."""

import struct

from ..core.models import Decoded, Fault, FieldValue, Frame

MEASUREMENTS = 0x611
PERMISSIONS = 0x612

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
_FAULTS: dict[int, tuple[Fault, ...]] = {
    0: (),
    1: (Fault("communication", "1"),),
    2: (Fault("temperature", "2"),),
}


class SyntheticBDriver:
    profile_id = "synthetic-b-v1"
    supported_fields = _MEASUREMENT_FIELDS | _PERMISSION_FIELDS

    def decode(self, frame: Frame) -> Decoded:
        if frame.frame_id == MEASUREMENTS:
            return self._measurements(frame.payload)
        if frame.frame_id == PERMISSIONS:
            return self._permissions(frame.payload)
        return Decoded({}, reason="unsupported_message")

    def _measurements(self, payload: bytes) -> Decoded:
        if len(payload) != 3:
            return Decoded({}, _MEASUREMENT_FIELDS, "bad_length")
        soc, voltage = struct.unpack(">BH", payload)
        if soc > 100:
            return Decoded({}, _MEASUREMENT_FIELDS, "out_of_range")
        return Decoded({"voltage_v": voltage / 100, "soc_pct": float(soc)})

    def _permissions(self, payload: bytes) -> Decoded:
        if len(payload) != 5:
            return Decoded({}, _PERMISSION_FIELDS, "bad_length")
        discharge, charge, fault, discharge_ok, charge_ok = payload
        if discharge_ok > 1 or charge_ok > 1:
            return Decoded({}, _PERMISSION_FIELDS, "bad_enum")
        values: dict[str, FieldValue] = {
            "charge_allowed": bool(charge_ok),
            "discharge_allowed": bool(discharge_ok),
            "charge_current_limit_a": float(charge),
            "discharge_current_limit_a": float(discharge),
        }
        if fault not in _FAULTS:
            # Only the fault evidence is suspect; limits and permissions stand.
            return Decoded(values, frozenset({"faults"}), "unknown_fault_code")
        values["faults"] = _FAULTS[fault]
        return Decoded(values)
