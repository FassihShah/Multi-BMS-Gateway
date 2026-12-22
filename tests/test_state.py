from dataclasses import replace
from datetime import timedelta
from threading import Thread

import pytest
from helpers import WINDOWS, Rig, a_measurement, a_permission
from pydantic import ValidationError

from multi_bms_gateway.core.models import (
    Decoded,
    Frame,
    Health,
    Quality,
    SourceMode,
)
from multi_bms_gateway.core.registry import DeviceBinding, Registry

A1 = ("first", "sim-a1", "synthetic-a-v1")
A2 = ("second", "sim-a2", "synthetic-a-v1")


def test_at_state_001_01_overlapping_ids_and_expiry_stay_independent() -> None:
    rig = Rig(A1, A2)
    rig.send("sim-a1", 0x501, a_measurement(512))
    rig.send("sim-a2", 0x501, a_measurement(498))
    rig.send("sim-a1", 0x502, a_permission(permits=0b11, faults=0))

    rig.clock.monotonic_now = 1.999
    before = rig.registry.snapshot().device("first")
    assert before.field("charge_allowed").quality == Quality.VALID
    rig.clock.monotonic_now = 2.0
    rig.clock.utc_now -= timedelta(days=1)  # wall clock changes do not affect age
    rig.send("sim-a1", 0x501, a_measurement(513))

    snapshot = rig.registry.snapshot()
    first, second = snapshot.device("first"), snapshot.device("second")
    assert first.field("voltage_v").value == 51.3
    assert first.field("voltage_v").quality == Quality.VALID
    assert first.field("charge_allowed").quality == Quality.STALE
    assert first.field("charge_allowed").value is True
    assert first.health == Health.DEGRADED
    assert second.field("voltage_v").value == 49.8
    assert second.field("voltage_v").quality == Quality.STALE
    assert second.field("charge_allowed").quality == Quality.MISSING


def test_at_state_001_02_zero_false_missing_and_unsupported_differ() -> None:
    rig = Rig(A1)
    initial = rig.registry.snapshot().device("first")
    assert initial.health == Health.INITIALIZING
    assert initial.field("charge_current_limit_a").value is None
    assert initial.field("faults").quality == Quality.MISSING
    assert initial.field("current_a").quality == Quality.UNSUPPORTED

    rig.send("sim-a1", 0x502, a_permission(permits=0, faults=0, charge=0))
    device = rig.registry.snapshot().device("first")
    assert device.field("charge_current_limit_a").value == 0.0
    assert device.field("charge_allowed").value is False
    assert device.field("faults").value == ()
    assert device.field("faults").quality == Quality.VALID


class _CurrentDriver:
    profile_id = "test-current"
    supported_fields = frozenset({"current_a"})

    def decode(self, frame: Frame) -> Decoded:
        return Decoded({"current_a": 0.0})


def test_at_state_001_02_zero_current() -> None:
    # Neither synthetic wire profile carries current, so use a test-only driver.
    rig = Rig()
    registry = Registry(
        "run",
        SourceMode.SIMULATION,
        [DeviceBinding("current", "sim-c", _CurrentDriver())],
        WINDOWS,
        rig.clock,
    )
    rig.transport.inject("sim-c", 1, b"")
    frame = rig.transport.receive()
    assert frame is not None
    registry.ingest(frame)
    current = registry.snapshot().device("current").field("current_a")
    assert (current.value, current.quality) == (0.0, Quality.VALID)


def test_at_state_001_02_superseded_and_duplicate_do_not_advance() -> None:
    rig = Rig(A1)
    rig.transport.inject("sim-a1", 0x501, a_measurement(500))
    rig.transport.inject("sim-a1", 0x501, a_measurement(510))
    older, newer = rig.transport.receive(), rig.transport.receive()
    assert older is not None and newer is not None
    rig.registry.ingest(newer)
    before = rig.registry.snapshot()

    rig.clock.monotonic_now = 1.5
    for late in (older, newer):
        rig.registry.ingest(replace(late, received_at_monotonic=1.5))

    after = rig.registry.snapshot()
    voltage = after.device("first").field("voltage_v")
    assert (voltage.value, voltage.age_s) == (51.0, 1.5)
    assert after.revision == before.revision
    assert [r.reason for r in after.rejections] == ["superseded", "superseded"]
    assert before.device("first").field("voltage_v").age_s == 0.0
    with pytest.raises(ValidationError):
        voltage.value = 0.0


@pytest.mark.parametrize(
    ("frame_id", "payload", "reason", "field"),
    [
        (0x501, b"\x00\x02\x20", "bad_length", "voltage_v"),
        (0x501, a_measurement(512, 1001), "out_of_range", "soc_pct"),
        (0x502, a_permission(permits=0b100), "reserved_bits", "charge_allowed"),
        (0x502, a_permission(faults=0b100), "reserved_bits", "faults"),
    ],
)
def test_malformed_frame_keeps_last_good_value_but_marks_it_invalid(
    frame_id: int, payload: bytes, reason: str, field: str
) -> None:
    rig = Rig(A1)
    rig.send("sim-a1", 0x501, a_measurement())
    rig.send("sim-a1", 0x502, a_permission())
    good = rig.registry.snapshot().device("first").field(field)

    rig.clock.monotonic_now = 1.0
    rig.send("sim-a1", frame_id, payload)

    snapshot = rig.registry.snapshot()
    bad = snapshot.device("first").field(field)
    assert bad.quality == Quality.INVALID
    assert (bad.value, bad.updated_at, bad.age_s) == (good.value, good.updated_at, 1.0)
    assert snapshot.rejections[-1].reason == reason


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"interface": "sim-other"}, "unknown_interface"),
        ({"run_id": "old-run"}, "wrong_run"),
        ({"source_mode": "replay"}, "wrong_source_mode"),
        ({"frame_id": 0x7FF}, "unsupported_message"),
    ],
)
def test_untrusted_envelope_leaves_state_unchanged(
    change: dict[str, object], reason: str
) -> None:
    rig = Rig(A1)
    rig.send("sim-a1", 0x501, a_measurement(500))
    before = rig.registry.snapshot()
    rig.transport.inject("sim-a1", 0x501, a_measurement(999))
    frame = rig.transport.receive()
    assert frame is not None

    rig.registry.ingest(replace(frame, **change))  # type: ignore[arg-type]

    after = rig.registry.snapshot()
    assert after.devices == before.devices
    assert after.revision == before.revision
    assert after.rejections[-1].reason == reason


def test_concurrent_reader_sees_whole_frames() -> None:
    rig = Rig(A1)
    rig.send("sim-a1", 0x501, a_measurement(100, 100))

    def write() -> None:
        for value in range(101, 601):
            rig.send("sim-a1", 0x501, a_measurement(value, value))

    writer = Thread(target=write)
    writer.start()
    while writer.is_alive():
        device = rig.registry.snapshot().device("first")
        assert device.field("voltage_v").value == device.field("soc_pct").value
    writer.join()


@pytest.mark.parametrize(
    "devices",
    [(A1, ("first", "sim-a2", A1[2])), (A1, ("second", "sim-a1", A1[2]))],
)
def test_ambiguous_bindings_are_rejected(
    devices: tuple[tuple[str, str, str], ...],
) -> None:
    with pytest.raises(ValueError, match="duplicate"):
        Rig(*devices)
