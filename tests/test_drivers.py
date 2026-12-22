import json
from pathlib import Path

import pytest
from helpers import Rig, a_measurement, a_permission

from multi_bms_gateway import main as cli
from multi_bms_gateway.core.models import (
    FaultRecord,
    Health,
    Quality,
    RegistrySnapshot,
)

A = ("sim-A", "sim-a", "synthetic-a-v1")
B = ("sim-B", "sim-b", "synthetic-b-v1")
# 51.2 V, 80 %, charge 12 A, discharge 8 A, charge only, temperature fault.
B_MEASUREMENT = bytes((80, 0x14, 0x00))
B_PERMISSION = bytes((8, 12, 2, 0, 1))


def _values(snapshot: RegistrySnapshot, device_id: str) -> dict[str, object]:
    values: dict[str, object] = {}
    for name, state in snapshot.device(device_id).fields:
        value: object = state.value
        if isinstance(state.value, tuple):
            value = [fault.category for fault in state.value]
        values[name] = (value, state.unit, state.quality)
    return values


def test_at_sim_003_01_two_encodings_normalize_alike() -> None:
    rig = Rig(A, B)
    rig.send("sim-a", 0x501, a_measurement())
    rig.send("sim-a", 0x502, a_permission())
    rig.send("sim-b", 0x611, B_MEASUREMENT)
    rig.send("sim-b", 0x612, B_PERMISSION)
    snapshot = rig.registry.snapshot()

    assert _values(snapshot, "sim-A") == _values(snapshot, "sim-B")
    assert snapshot.device("sim-A").health == Health.FAULTED
    faults: dict[str, FaultRecord] = {}
    for device_id in ("sim-A", "sim-B"):
        value = snapshot.device(device_id).field("faults").value
        assert isinstance(value, tuple)
        (faults[device_id],) = value
        assert faults[device_id].origin == device_id
    assert (faults["sim-A"].native_code, faults["sim-B"].native_code) == ("bit0", "2")


@pytest.mark.parametrize(
    ("interface", "frame_id", "payload", "updated"),
    [
        ("sim-a", 0x501, a_measurement(), {"voltage_v", "soc_pct"}),
        ("sim-b", 0x611, B_MEASUREMENT, {"voltage_v", "soc_pct"}),
    ],
)
def test_at_sim_003_01_a_frame_updates_only_its_own_fields(
    interface: str, frame_id: int, payload: bytes, updated: set[str]
) -> None:
    rig = Rig(A, B)
    rig.send(interface, frame_id, payload)
    touched = {
        name
        for device in rig.registry.snapshot().devices
        for name, state in device.fields
        if state.updated_at is not None
    }
    assert touched == updated


def test_unknown_b_fault_code_invalidates_only_fault_evidence() -> None:
    rig = Rig(B)
    rig.send("sim-b", 0x612, B_PERMISSION)
    rig.send("sim-b", 0x612, bytes((8, 0, 9, 0, 0)))
    device = rig.registry.snapshot().device("sim-B")

    assert device.field("faults").quality == Quality.INVALID
    assert device.field("faults").value  # last known fault is retained
    assert device.field("charge_allowed").value is False
    assert device.field("charge_current_limit_a").value == 0.0
    assert device.health == Health.FAULTED


@pytest.mark.parametrize(
    ("frame_id", "payload", "reason", "field"),
    [
        (0x611, b"\x50\x14", "bad_length", "voltage_v"),
        (0x611, b"\x65\x14\x00", "out_of_range", "soc_pct"),
        (0x612, bytes((8, 12, 0, 2, 1)), "bad_enum", "discharge_allowed"),
        (0x612, bytes((8, 12, 0, 1)), "bad_length", "faults"),
    ],
)
def test_malformed_b_frame_is_rejected(
    frame_id: int, payload: bytes, reason: str, field: str
) -> None:
    rig = Rig(B)
    rig.send("sim-b", 0x611, B_MEASUREMENT)
    rig.send("sim-b", 0x612, B_PERMISSION)
    rig.send("sim-b", frame_id, payload)
    snapshot = rig.registry.snapshot()
    assert snapshot.device("sim-B").field(field).quality == Quality.INVALID
    assert snapshot.rejections[-1].reason == reason


def test_at_sim_001_01_runs_repeat_and_only_the_silent_battery_expires() -> None:
    def run() -> list[RegistrySnapshot]:
        rig = Rig(A, B)
        rig.send("sim-a", 0x502, a_permission())
        rig.send("sim-b", 0x612, B_PERMISSION)
        states = []
        for second in range(4):
            rig.clock.monotonic_now = float(second)
            rig.send("sim-a", 0x501, a_measurement())
            if second == 0:  # sim-B then disconnects
                rig.send("sim-b", 0x611, B_MEASUREMENT)
            states.append(rig.registry.snapshot())
        return states

    first = run()
    assert first == run()
    last = first[-1]
    assert last.device("sim-A").field("voltage_v").quality == Quality.VALID
    assert last.device("sim-B").field("voltage_v").quality == Quality.STALE


def test_at_sim_003_02_entry_point_publishes_both_devices(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert cli.main(["--config", "config/simulation.yaml"]) == 0
    snapshot = json.loads(capsys.readouterr().out.splitlines()[1])
    voltages = {
        d["device_id"]: dict(d["fields"])["voltage_v"]["value"]
        for d in snapshot["devices"]
    }
    assert voltages == {"sim-A": 51.2, "sim-B": 49.8}


def test_at_sim_003_02_core_names_no_driver_profile() -> None:
    package = Path("src/multi_bms_gateway")
    for path in (package / "core").glob("*.py"):
        source = path.read_text("utf-8")
        assert "synthetic" not in source, path
        assert "drivers.synthetic" not in source, path
