from dataclasses import replace

import pytest
from helpers import Rig, a_measurement, a_permission

from multi_bms_gateway.core.virtual_bms import VirtualBms
from multi_bms_gateway.drivers.inverter_synthetic import (
    Reply,
    SyntheticInverterProfile,
)
from multi_bms_gateway.interfaces.inverter_sink import InProcessSink
from multi_bms_gateway.safety.evaluator import Decision, SafetyState, evaluate
from multi_bms_gateway.safety.tx_policy import OutputGate

A = ("sim-A", "sim-a", "synthetic-a-v1")
B = ("sim-B", "sim-b", "synthetic-b-v1")
HEALTHY = a_permission(permits=0b11, faults=0)


class Bench:
    def __init__(self) -> None:
        self.rig = Rig(A, B)
        self.sink = InProcessSink()
        self.profile = SyntheticInverterProfile()
        self.bms = VirtualBms(self.rig.registry, "sim-A", self.profile, self.sink)

    def healthy(self) -> "Bench":
        self.rig.send("sim-a", 0x501, a_measurement())
        self.rig.send("sim-a", 0x502, HEALTHY)
        return self

    def replies(self) -> list[Reply]:
        return [self.profile.decode(payload) for _, payload in self.sink.received]


def test_at_inv_001_01_healthy_exchange_reaches_the_peer() -> None:
    bench = Bench().healthy()
    decision, submitted = bench.bms.respond()
    assert submitted
    assert decision.state == SafetyState.READY
    assert bench.replies() == [Reply(True, True, 51.2, 80.0, 12.0, 8.0)]


def test_at_inv_001_01_expired_permission_stops_output() -> None:
    bench = Bench().healthy()
    bench.bms.respond()
    bench.rig.clock.monotonic_now = 2.0
    bench.rig.send("sim-a", 0x501, a_measurement())

    decision, submitted = bench.bms.respond()

    assert not submitted
    assert len(bench.sink.received) == 1
    assert decision.voltage_v == 51.2
    assert not decision.charge.permitted and decision.charge.limit_a is None
    assert "permission_stale" in decision.charge.reasons
    assert list(bench.bms.transitions) == [
        (None, SafetyState.READY),
        (SafetyState.READY, SafetyState.DEGRADED),
    ]


@pytest.mark.parametrize(
    ("frames", "state", "charge", "discharge", "reason"),
    [
        ([(0x502, a_permission(0b10, 0))], "ready", False, True, "denied_by_battery"),
        ([(0x502, a_permission(0b11, 0b01))], "faulted", False, False, "native_fault"),
        ([(0x502, b"\x03")], "degraded", False, False, "permission_invalid"),
        ([(0x501, b"\x00")], "degraded", False, False, "voltage_v_invalid"),
    ],
)
def test_at_safe_001_01_restrictions_are_recorded(
    frames: list[tuple[int, bytes]],
    state: str,
    charge: bool,
    discharge: bool,
    reason: str,
) -> None:
    bench = Bench().healthy()
    for frame_id, payload in frames:
        bench.rig.send("sim-a", frame_id, payload)
    decision = bench.bms.decision()
    assert decision.state == state
    assert (decision.charge.permitted, decision.discharge.permitted) == (
        charge,
        discharge,
    )
    assert reason in decision.charge.reasons


def test_at_safe_001_01_missing_evidence_invents_nothing() -> None:
    bench = Bench()
    bench.rig.send("sim-a", 0x501, a_measurement())
    decision, submitted = bench.bms.respond()
    assert not submitted and bench.sink.received == []
    assert decision.charge.limit_a is None
    assert {"permission_missing", "limit_missing"} <= set(decision.charge.reasons)


def test_at_safe_001_01_initial_state_and_unknown_source() -> None:
    bench = Bench()
    assert bench.bms.decision().state == SafetyState.INITIALIZING
    unknown = evaluate(bench.rig.registry.snapshot(), "sim-Z")
    assert unknown.state == SafetyState.BLOCKED
    assert not unknown.may_reply


def test_battery_denial_and_zero_limit_are_reported_as_such() -> None:
    bench = Bench().healthy()
    bench.rig.send("sim-a", 0x502, a_permission(0b01, 0, charge=0))
    assert bench.bms.respond()[1]
    assert bench.replies() == [Reply(True, False, 51.2, 80.0, 0.0, 0.0)]


@pytest.mark.parametrize(
    ("invalidate", "reason"),
    [
        ("expire", "no_current_authority"),
        ("disconnect", "link_down"),
        ("fault", "no_current_authority"),
        ("update", "decision_changed"),
    ],
)
def test_at_safe_002_02_invalidated_proposal_cannot_escape(
    invalidate: str, reason: str
) -> None:
    bench = Bench().healthy()
    _, proposal = bench.bms.propose()
    assert proposal is not None

    if invalidate == "expire":
        bench.rig.clock.monotonic_now = 2.0  # exactly the expiry instant
        bench.rig.send("sim-a", 0x501, a_measurement())
    elif invalidate == "disconnect":
        bench.sink.connected = False
    elif invalidate == "fault":
        bench.rig.send("sim-a", 0x502, a_permission(0b11, 0b01))
    else:
        bench.rig.send("sim-a", 0x502, a_permission(0b11, 0, charge=50))

    assert not bench.bms.gate.submit(proposal)
    assert bench.sink.received == []
    assert bench.bms.gate.records[-1].reason == reason


def test_at_inv_001_03_only_sim_a_feeds_the_peer() -> None:
    bench = Bench().healthy()
    b_measurement, b_permission = bytes((55, 0x13, 0x74)), bytes((10, 6, 0, 1, 1))
    bench.rig.send("sim-b", 0x611, b_measurement)
    bench.rig.send("sim-b", 0x612, b_permission)
    _, proposal = bench.bms.propose()
    assert proposal is not None
    bench.rig.send("sim-b", 0x611, b_measurement)
    assert bench.bms.gate.submit(proposal)  # B's updates do not disturb A
    assert bench.replies()[0].voltage_v == 51.2

    bench.rig.clock.monotonic_now = 2.0
    bench.rig.send("sim-b", 0x611, b_measurement)
    bench.rig.send("sim-b", 0x612, b_permission)
    decision, submitted = bench.bms.respond()

    assert decision.source_device_id == "sim-A" and not submitted
    assert len(bench.sink.received) == 1
    snapshot = bench.rig.registry.snapshot()
    assert snapshot.device("sim-B").field("charge_allowed").quality == "valid"


def test_other_mode_is_blocked_and_other_run_is_refused() -> None:
    bench = Bench().healthy()
    snapshot = bench.rig.registry.snapshot()
    replayed = snapshot.device("sim-A").model_copy(update={"source_mode": "replay"})
    blocked = evaluate(snapshot.model_copy(update={"devices": (replayed,)}), "sim-A")
    assert blocked.state == SafetyState.BLOCKED and not blocked.may_reply

    _, proposal = bench.bms.propose()
    assert proposal is not None
    assert isinstance(proposal.decision, Decision)
    old = proposal.decision.model_copy(update={"run_id": "old-run"})
    assert not bench.bms.gate.submit(replace(proposal, decision=old))
    assert bench.sink.received == []
    assert bench.bms.gate.records[-1].reason == "wrong_run"


def test_gate_refuses_any_other_sink_type() -> None:
    class OtherSink(InProcessSink):
        pass

    with pytest.raises(TypeError):
        OutputGate(OtherSink(), Bench().bms.decision)
