"""AT-INV-001-04 with a fake backend. No device is opened.

The request and reply frames are fixtures. No real inverter defines them.
"""

import pytest
from helpers import Rig, a_measurement, a_permission
from test_battery_can import FakeBackend

from multi_bms_gateway.interfaces.can import CanMessage, MisboundInterface
from multi_bms_gateway.interfaces.inverter_can import (
    InverterBinding,
    InverterCanAdapter,
    InverterContract,
)
from multi_bms_gateway.safety.evaluator import Decision, evaluate
from multi_bms_gateway.safety.session import Grant, Scope, Session
from multi_bms_gateway.safety.tx_policy import OutputGate, Proposal

CHANNEL = "mock-can-b"
OTHER = "mock-can-a"
MOCK = "mock_physical"
SCOPE = Scope("run", "battery", CHANNEL, "synthetic-a-v1")
CONTRACT = InverterContract(0x20, b"\x01", frozenset({0x21}), verified=True)
REPLY = (CHANNEL, 0x21, b"ok")
REQUEST = CanMessage(0x20, b"\x01")


class Bench:
    def __init__(
        self, contract: InverterContract = CONTRACT, mode: str = "supervised"
    ) -> None:
        self.rig = Rig(("battery", OTHER, "synthetic-a-v1"))
        self.backend = FakeBackend()
        supervised = mode == "supervised"
        self.session = Session(SCOPE, self.rig.clock, MOCK) if supervised else None
        self.adapter = InverterCanAdapter(
            InverterBinding(
                CHANNEL, "usb-b", OTHER, "supervised" if supervised else "listen"
            ),
            self.backend,
            self.rig.clock,
            contract,
            self.session,
            self.answer,
        )
        self.gate = (
            OutputGate(self.adapter.sink, self.decision, session=self.session)
            if self.session
            else None
        )
        self.frame = (0x21, b"ok")
        self.battery()

    def decision(self) -> Decision:
        found = evaluate(self.rig.registry.snapshot(), "battery")
        return found.model_copy(update={"source_mode": MOCK})

    def proposal(self) -> Proposal:
        assert self.session
        return Proposal(
            self.decision(), *self.frame, authorization=self.session.generation
        )

    def answer(self) -> None:
        assert self.gate
        self.gate.submit(self.proposal())

    def battery(self) -> None:
        self.rig.send(OTHER, 0x501, a_measurement())
        self.rig.send(OTHER, 0x502, a_permission(0b11, 0))

    def grant(self) -> bool:
        assert self.session
        until = self.rig.clock.monotonic() + 60
        return self.session.activate(Grant(SCOPE, "normal", until, "fixture"))

    def request(self, message: CanMessage = REQUEST) -> None:
        self.backend.receivers[-1][0].messages.append(message)
        self.adapter.poll()

    def reason(self) -> str:
        assert self.gate
        return self.gate.records[-1].reason

    def reopen(self) -> None:
        self.rig.clock.monotonic_now += 1.0
        self.adapter.poll()
        assert self.adapter.up


def running() -> Bench:
    bench = Bench()
    assert bench.adapter.open() and bench.grant()
    return bench


@pytest.mark.parametrize(
    ("channel", "adapter_id", "battery"),
    [
        (OTHER, "usb-b", CHANNEL),  # swapped
        ("missing", "usb-b", OTHER),
        (CHANNEL, "usb-b", CHANNEL),
        (CHANNEL, "usb-b", "missing"),
        ("alias", "usb-a", OTHER),
    ],
)
def test_at_inv_001_04_invalid_bindings_fail_before_open(
    channel: str, adapter_id: str, battery: str
) -> None:
    backend = FakeBackend()
    with pytest.raises(MisboundInterface):
        InverterCanAdapter(
            InverterBinding(channel, adapter_id, battery),
            backend,
            Rig().clock,
            CONTRACT,
        )
    assert not backend.receivers and not backend.senders


def test_at_inv_001_04_session_and_sink_must_match_the_channel() -> None:
    bench = Bench()
    elsewhere = Session(Scope("run", "battery", OTHER, "p"), bench.rig.clock, MOCK)
    with pytest.raises(MisboundInterface):
        InverterCanAdapter(
            InverterBinding(CHANNEL, "usb-b", OTHER, "supervised"),
            bench.backend,
            bench.rig.clock,
            CONTRACT,
            elsewhere,
        )
    for session in (None, elsewhere):
        with pytest.raises(ValueError, match="bound to its channel"):
            OutputGate(bench.adapter.sink, bench.decision, session=session)
    with pytest.raises(TypeError):
        OutputGate(object(), bench.decision)  # type: ignore[arg-type]


def test_at_inv_001_04_allowed_request_is_answered_on_the_inverter_only() -> None:
    bench = running()
    bench.request()
    assert bench.backend.sent == [REPLY]
    assert [s.channel for s in bench.backend.senders] == [CHANNEL]


@pytest.mark.parametrize(
    ("contract", "mode"),
    [
        (CONTRACT, "listen"),
        (InverterContract(0x20, b"\x01", frozenset({0x21})), "supervised"),
    ],
)
def test_at_inv_001_04_no_sender_without_mode_and_evidence(
    contract: InverterContract, mode: str
) -> None:
    bench = Bench(contract, mode)
    assert bench.adapter.open()
    bench.request()
    assert not bench.backend.senders and not bench.backend.sent
    assert bench.backend.receivers[-1][1] is True  # listen-only


@pytest.mark.parametrize(
    "message",
    [
        CanMessage(0x22, b"\x01"),
        CanMessage(0x20, b"\x02"),
        CanMessage(0x20, b"\x01", extended=True),
        CanMessage(0x20, b"\x01", remote=True),
    ],
)
def test_undeclared_requests_get_no_answer(message: CanMessage) -> None:
    bench = running()
    bench.request(message)
    assert not bench.backend.sent


@pytest.mark.parametrize("frame", [(0x22, b"ok"), (0x21, bytes(9))])
def test_gate_refuses_frames_outside_the_contract(frame: tuple[int, bytes]) -> None:
    bench = running()
    bench.frame = frame
    bench.request()
    assert bench.reason() == "unsupported_frame" and not bench.backend.sent


def test_at_inv_001_04_stale_evidence_is_not_answered() -> None:
    bench = running()
    bench.rig.clock.monotonic_now += 2.0
    bench.request()
    assert bench.reason() == "no_current_authority" and not bench.backend.sent


@pytest.mark.parametrize("failure", ["bus_off", "overrun", "io_error", "backlog"])
def test_at_inv_001_04_bus_errors_and_reopen_restore_nothing(failure: str) -> None:
    bench = running()
    queued = bench.proposal()
    receiver = bench.backend.receivers[-1][0]
    if failure == "io_error":
        receiver.broken = True
    elif failure == "backlog":
        receiver.messages.extend([CanMessage(0x20, b"\x01")] * 65)
    else:
        receiver.bus = "bus_off" if failure == "bus_off" else "overrun"
    bench.adapter.poll()
    assert not bench.adapter.up and receiver.closed
    assert bench.adapter.history[-1][1] == failure
    assert bench.gate
    assert not bench.gate.submit(queued) and bench.reason() == "link_down"

    bench.reopen()
    bench.battery()
    bench.request()
    assert bench.reason() == "recovery_required" and not bench.backend.sent
    assert bench.session
    bench.session.recover("fixture")
    assert not bench.gate.submit(queued) and bench.reason() == "no_grant"
    assert bench.grant()
    assert not bench.gate.submit(queued)
    assert bench.reason() == "authorization_changed"
    bench.request()
    assert bench.backend.sent == [REPLY]


def test_at_inv_001_04_uncertain_send_is_reported_and_not_retried() -> None:
    bench = running()
    bench.backend.senders[-1].fails = True
    bench.request()
    assert bench.reason() == "uncertain_send"
    assert bench.adapter.history[-1][1] == "uncertain_send"
    assert not bench.adapter.up and not bench.backend.sent
    bench.reopen()
    bench.battery()
    bench.request()
    assert bench.reason() == "recovery_required" and not bench.backend.sent
