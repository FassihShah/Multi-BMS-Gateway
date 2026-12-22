"""Mock supervision: the normal gate, the in-process sink as spy, no devices."""

import ast
from collections.abc import Callable
from pathlib import Path

import pytest
from helpers import Rig, a_measurement, a_permission
from test_events import Bench as EventBench

from multi_bms_gateway.interfaces.inverter_sink import InProcessSink
from multi_bms_gateway.safety.evaluator import Decision, evaluate
from multi_bms_gateway.safety.session import FaultResponse, Grant, Scope, Session
from multi_bms_gateway.safety.tx_policy import OutputGate, Proposal

# Simulated frames relabelled so that only the harness treats them as physical.
MOCK = "mock_physical"
RESPONSE = FaultResponse(0x702, b"\x00")
SCOPE = Scope("run", "sim-A", "mock-can-b", "synthetic-a-v1")


class Harness:
    def __init__(self, fault_response: FaultResponse | None = None) -> None:
        self.rig = Rig(("sim-A", "sim-a", "synthetic-a-v1"))
        self.sink = InProcessSink()
        self.source_mode = MOCK
        self.session = Session(SCOPE, self.rig.clock, MOCK, fault_response)
        self.gate = OutputGate(self.sink, self.decision, session=self.session)
        self.battery()

    def decision(self) -> Decision:
        found = evaluate(self.rig.registry.snapshot(), "sim-A")
        return found.model_copy(update={"source_mode": self.source_mode})

    def battery(self, fault: int = 0) -> None:
        self.rig.send("sim-a", 0x501, a_measurement(512, 800))
        self.rig.send("sim-a", 0x502, a_permission(0b11, fault))

    def grant(
        self, role: str = "normal", until: float = 60.0, scope: Scope = SCOPE
    ) -> bool:
        return self.session.activate(
            Grant(scope, role, until, "fixture-approval")  # type: ignore[arg-type]
        )

    def encode(self) -> Proposal:
        return Proposal(
            self.decision(), 0x700, b"ok", authorization=self.session.generation
        )

    def respond(self) -> Proposal:
        return Proposal(
            self.decision(),
            RESPONSE.frame_id,
            RESPONSE.payload,
            "fault_response",
            self.session.generation,
        )

    def outcome(self, proposal: Proposal) -> str:
        self.gate.submit(proposal)
        return self.gate.records[-1].reason


def test_at_safe_002_03_matching_grant_permits_exactly_one_submission() -> None:
    bench = Harness()
    assert bench.outcome(bench.encode()) == "no_grant"
    assert bench.grant()
    assert bench.outcome(bench.encode()) == "submitted"
    assert bench.sink.received == [(0x700, b"ok")]


@pytest.mark.parametrize(
    "field", ["run_id", "source_device_id", "interface", "profile_id"]
)
def test_at_safe_002_03_grant_for_another_scope_is_refused(field: str) -> None:
    bench = Harness()
    other = Scope(**(SCOPE.__dict__ | {field: "other"}))
    assert not bench.grant(scope=other)
    assert bench.outcome(bench.encode()) == "no_grant"
    assert bench.sink.received == []


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"run_id": "other"}, "wrong_run"),
        ({"source_device_id": "sim-B"}, "wrong_source"),
        ({"source_mode": "simulation"}, "source_not_permitted"),
        ({"source_mode": "unidentified"}, "source_not_permitted"),
        ({"profile_id": "other"}, "wrong_profile"),
    ],
)
def test_at_safe_002_01_mismatched_decision_is_rejected(
    change: dict[str, str], reason: str
) -> None:
    bench = Harness()
    assert bench.grant()
    real = bench.decision
    bench.gate = OutputGate(
        bench.sink,
        lambda: real().model_copy(update=change),
        session=bench.session,
    )
    proposal = bench.encode()
    altered = Proposal(
        proposal.decision.model_copy(update=change),  # type: ignore[attr-defined]
        proposal.frame_id,
        proposal.payload,
        authorization=proposal.authorization,
    )
    assert bench.outcome(altered) == reason
    assert bench.sink.received == []


@pytest.mark.parametrize(
    ("event", "reason"),
    [
        (lambda b: setattr(b.rig.clock, "monotonic_now", 1.0), "grant_expired"),
        (lambda b: b.session.revoke(), "no_grant"),
        (lambda b: (b.session.revoke(), b.grant()), "authorization_changed"),
        (lambda b: setattr(b.sink, "connected", False), "link_down"),
    ],
)
def test_at_safe_002_04_authority_lost_after_encoding(
    event: Callable[[Harness], object], reason: str
) -> None:
    bench = Harness()
    assert bench.grant(until=1.0)
    proposal = bench.encode()
    event(bench)
    assert bench.outcome(proposal) == reason
    assert bench.sink.received == []


def test_at_safe_002_04_field_expiry_at_the_boundary() -> None:
    bench = Harness()
    assert bench.grant()
    proposal = bench.encode()
    bench.rig.clock.monotonic_now = 2.0
    assert bench.outcome(proposal) == "no_current_authority"
    assert bench.sink.received == []


@pytest.mark.parametrize("trigger", ["fault", "link", "mode_change"])
def test_at_safe_003_01_recovery_never_resumes_by_itself(trigger: str) -> None:
    bench = Harness()
    assert bench.grant()
    if trigger == "fault":
        bench.battery(fault=2)
        bench.gate.submit(bench.encode())
        bench.battery(fault=0)
    elif trigger == "link":
        bench.sink.connected = False
        bench.gate.submit(bench.encode())
        bench.sink.connected = True  # reconnect
        bench.battery()
    else:
        bench.session.revoke("mode_change")
    assert bench.outcome(bench.encode()) in ("recovery_required", "no_grant")
    assert bench.sink.received == []
    if trigger != "mode_change":
        assert not bench.grant()
        bench.session.recover("fixture-recovery")
        assert bench.outcome(bench.encode()) == "no_grant"
        assert any(e.startswith("latched:") for _, e in bench.session.history)
    assert bench.grant()
    assert bench.outcome(bench.encode()) == "submitted"


def test_at_safe_003_01_restart_rejects_old_grant_and_proposal() -> None:
    bench = Harness()
    assert bench.grant()
    old_proposal = bench.encode()
    old_grant = Grant(SCOPE, "normal", 60.0, "fixture-approval")

    restarted = Session(
        Scope("run-2", "sim-A", "mock-can-b", "synthetic-a-v1"), bench.rig.clock, MOCK
    )
    assert not restarted.activate(old_grant)
    gate = OutputGate(
        bench.sink,
        lambda: bench.decision().model_copy(update={"run_id": "run-2"}),
        session=restarted,
    )
    assert not gate.submit(old_proposal)
    assert gate.records[-1].reason == "wrong_run"
    assert bench.sink.received == []


def test_at_safe_003_02_only_the_defined_fault_response_passes_once() -> None:
    bench = Harness(RESPONSE)
    assert bench.grant()
    queued = bench.encode()
    bench.battery(fault=2)
    assert bench.outcome(bench.respond()) == "no_grant"
    assert bench.grant("fault_response")
    wrong = Proposal(
        bench.decision(), 0x702, b"\x01", "fault_response", bench.session.generation
    )
    assert bench.outcome(wrong) == "not_the_defined_response"
    assert bench.outcome(bench.respond()) == "submitted"
    assert bench.outcome(bench.respond()) == "response_already_sent"
    assert bench.outcome(queued) == "recovery_required"
    assert bench.sink.received == [(0x702, b"\x00")]


@pytest.mark.parametrize(
    ("policy", "until", "reason"),
    [(None, 60.0, "no_fault_policy"), (RESPONSE, 1.0, "grant_expired")],
)
def test_at_safe_003_02_absent_policy_or_expired_response(
    policy: FaultResponse | None, until: float, reason: str
) -> None:
    bench = Harness(policy)
    bench.battery(fault=2)
    assert bench.grant("fault_response", until)
    bench.rig.clock.monotonic_now = 1.0
    assert bench.outcome(bench.respond()) == reason
    assert bench.sink.received == []


def test_without_a_session_no_fault_response_can_be_sent() -> None:
    bench = Harness(RESPONSE)
    plain = OutputGate(bench.sink, bench.decision)
    assert not plain.submit(bench.respond())
    assert plain.records[-1].reason == "no_fault_policy"


def test_nothing_in_the_application_builds_a_session() -> None:
    for path in Path("src").rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text("utf-8"))):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                assert node.func.id not in ("Session", "Grant"), path


def test_at_rel_001_01_backlog_cannot_extend_validity() -> None:
    bench = Harness()
    assert bench.grant()
    transport = bench.rig.transport
    with pytest.raises(Exception) as full:
        for _ in range(1000):
            transport.inject("sim-a", 0x502, a_permission(0b11, 0))
    assert type(full.value).__name__ == "Full"
    bench.rig.clock.monotonic_now = 5.0  # the worker was stalled
    while (frame := transport.receive()) is not None:
        bench.rig.registry.ingest(frame)
    assert bench.decision().charge.permitted is False
    assert bench.outcome(bench.encode()) == "no_current_authority"


def test_at_rel_001_01_diagnostic_load_and_failure_change_nothing(
    tmp_path: Path,
) -> None:
    blocked = tmp_path / "file"
    blocked.write_text("x", encoding="utf-8")
    bench = EventBench(blocked / "events.sqlite3", queue=1)
    bench.simulation.tick()
    for _ in range(200):
        assert bench.client.get("/api/v1/overview").status_code == 200
    bench.rig.clock.monotonic_now = 2.5  # no new permission after 1 s
    bench.simulation.tick()
    bench.writer.write_pending()
    body = bench.client.get("/api/v1/overview").json()
    assert body["event_history"]["degraded"]
    assert not body["replied_this_cycle"]
    assert not body["decision"]["charge"]["permitted"]


@pytest.mark.parametrize(
    ("mode", "sends"),
    [("simulation", True), ("replay", True), ("monitoring", False), (MOCK, False)],
)
def test_at_safe_002_01_policy_for_each_mode_without_a_session(
    mode: str, sends: bool
) -> None:
    bench = Harness()
    snapshot = bench.rig.registry.snapshot()
    device = snapshot.device("sim-A").model_copy(update={"source_mode": mode})
    altered = snapshot.model_copy(update={"devices": (device,)})
    gate = OutputGate(bench.sink, lambda: evaluate(altered, "sim-A"))

    assert gate.submit(Proposal(evaluate(altered, "sim-A"), 0x700, b"ok")) is sends
    assert bool(bench.sink.received) is sends
