"""AT-BAT-002-02 and AT-BAT-003-01 with a fake backend. No device is opened.

The exchange contract is a test fixture. No real battery defines these messages.
"""

import subprocess
import sys
from collections import deque
from dataclasses import replace

import pytest
from helpers import Rig, a_measurement, a_permission

from multi_bms_gateway.core.models import Health, Quality, SourceMode
from multi_bms_gateway.interfaces.battery_can import (
    BatteryBinding,
    BatteryCanAdapter,
    Link,
)
from multi_bms_gateway.interfaces.can import BusState, CanMessage, MisboundInterface
from multi_bms_gateway.safety.battery_tx import (
    BatteryGate,
    BatteryGrant,
    BatteryScope,
    Exchange,
    ExchangeContract,
)

CHANNEL = "mock-can-a"
SCOPE = BatteryScope("run", "battery", CHANNEL, "synthetic-a-v1")
EXCHANGES = {
    "request": Exchange("request", 0x10, b"\x01", 0x502, 0.5),
    "handshake": Exchange("handshake", 0x11, b"\x02", 0x12, 0.5),
    "heartbeat": Exchange("heartbeat", 0x13, b"\x03"),
}
CONTRACT = ExchangeContract("synthetic-a-v1", verified=True, exchanges=EXCHANGES)


class FakeReceiver:
    def __init__(self) -> None:
        self.messages: deque[CanMessage] = deque()
        self.bus: BusState = "ok"
        self.broken = False
        self.closed = False

    def receive(self) -> CanMessage | None:
        if self.broken:
            raise OSError("gone")
        return self.messages.popleft() if self.messages else None

    def backlog(self) -> int:
        return len(self.messages)

    def state(self) -> BusState:
        return self.bus

    def close(self) -> None:
        self.closed = True


class FakeSender:
    def __init__(self, sent: list[tuple[str, int, bytes]], channel: str) -> None:
        self.sent = sent
        self.channel = channel
        self.fails = False

    def send(self, frame_id: int, payload: bytes) -> None:
        if self.fails:
            raise OSError("no acknowledgement")
        self.sent.append((self.channel, frame_id, payload))

    def close(self) -> None:
        pass


class FakeBackend:
    def __init__(self) -> None:
        self.adapters = {CHANNEL: "usb-a", "mock-can-b": "usb-b", "alias": "usb-a"}
        self.receivers: list[tuple[FakeReceiver, bool]] = []
        self.senders: list[FakeSender] = []
        self.sent: list[tuple[str, int, bytes]] = []
        self.refuse = False

    def identify(self, channel: str) -> str | None:
        return self.adapters.get(channel)

    def open_receiver(self, channel: str, listen_only: bool) -> FakeReceiver:
        if self.refuse:
            raise OSError("not present")
        receiver = FakeReceiver()
        self.receivers.append((receiver, listen_only))
        return receiver

    def open_sender(self, channel: str) -> FakeSender:
        sender = FakeSender(self.sent, channel)
        self.senders.append(sender)
        return sender


class Bus:
    def __init__(
        self,
        mode: str = "monitoring",
        contract: ExchangeContract | None = None,
    ) -> None:
        self.rig = Rig(("battery", CHANNEL, "synthetic-a-v1"))
        self.backend = FakeBackend()
        self.faults: list[str] = []
        supervised = mode == "supervised"
        self.gate = BatteryGate(SCOPE, self.rig.clock, contract) if supervised else None
        self.adapter = BatteryCanAdapter(
            BatteryBinding(
                CHANNEL,
                "usb-a",
                "supervised" if supervised else "monitoring",
                "mock-can-b" if supervised else None,
            ),
            self.backend,
            self.rig.registry,
            self.rig.clock,
            "run",
            SourceMode.SIMULATION,
            gate=self.gate,
            on_fault=self.faults.append,
        )

    @property
    def receiver(self) -> FakeReceiver:
        return self.backend.receivers[-1][0]

    def arrive(self, frame_id: int, payload: bytes) -> None:
        self.receiver.messages.append(CanMessage(frame_id, payload))
        self.adapter.poll()

    def wait(self, seconds: float) -> None:
        self.rig.clock.monotonic_now += seconds

    def healthy(self) -> None:
        self.arrive(0x501, a_measurement())
        self.arrive(0x502, a_permission(faults=0))

    def device(self) -> tuple[Health, Quality, Quality]:
        device = self.rig.registry.snapshot().device("battery")
        return (
            device.health,
            device.field("voltage_v").quality,
            device.field("charge_allowed").quality,
        )

    def grant(self, seconds: float = 10.0) -> bool:
        assert self.gate
        return self.gate.activate(
            BatteryGrant(SCOPE, self.rig.clock.monotonic() + seconds, "test")
        )

    def submit(self, action: str) -> bool:
        assert self.gate
        proposal = self.gate.propose(action)
        assert proposal
        return self.gate.submit(proposal)

    def reason(self) -> str:
        assert self.gate
        return self.gate.records[-1].reason


def supervised(contract: ExchangeContract = CONTRACT) -> Bus:
    bus = Bus("supervised", contract)
    assert bus.adapter.open()
    return bus


@pytest.mark.parametrize(
    ("channel", "adapter_id", "inverter"),
    [
        ("missing", "usb-a", None),
        ("mock-can-b", "usb-a", None),
        (CHANNEL, "usb-a", "alias"),
        (CHANNEL, "usb-a", CHANNEL),
        (CHANNEL, "usb-a", "missing"),
    ],
)
def test_at_bat_002_02_misbinding_is_rejected_before_open(
    channel: str, adapter_id: str, inverter: str | None
) -> None:
    rig = Rig(("battery", channel, "synthetic-a-v1"))
    backend = FakeBackend()
    with pytest.raises(MisboundInterface):
        BatteryCanAdapter(
            BatteryBinding(channel, adapter_id, inverter_channel=inverter),
            backend,
            rig.registry,
            rig.clock,
            "run",
            SourceMode.SIMULATION,
        )
    assert not backend.receivers and not backend.senders


def test_at_bat_002_02_monitoring_is_receive_only() -> None:
    bus = Bus()
    assert bus.adapter.open()
    bus.healthy()
    assert bus.device() == (Health.HEALTHY, Quality.VALID, Quality.VALID)
    assert [listen_only for _, listen_only in bus.backend.receivers] == [True]
    assert not bus.backend.senders and not bus.backend.sent
    with pytest.raises(ValueError, match="no send capability"):
        BatteryCanAdapter(
            BatteryBinding(CHANNEL, "usb-a"),
            bus.backend,
            bus.rig.registry,
            bus.rig.clock,
            "run",
            SourceMode.SIMULATION,
            gate=BatteryGate(SCOPE, bus.rig.clock, CONTRACT),
        )


@pytest.mark.parametrize("failure", ["bus_off", "overrun", "io_error", "backlog"])
def test_at_bat_002_02_failure_invalidates_and_reconnect_needs_evidence(
    failure: str,
) -> None:
    bus = Bus()
    bus.adapter.open()
    bus.healthy()
    old = bus.receiver
    if failure == "io_error":
        old.broken = True
    elif failure == "backlog":
        old.messages.extend([CanMessage(0x501, a_measurement(999))] * 65)
    else:
        old.bus = "bus_off" if failure == "bus_off" else "overrun"
    bus.adapter.poll()

    assert bus.adapter.link == Link.DOWN and old.closed
    assert bus.faults == [failure]
    assert bus.device() == (Health.DEGRADED, Quality.INVALID, Quality.INVALID)
    voltage = bus.rig.registry.snapshot().device("battery").field("voltage_v")
    assert voltage.value == 51.2  # last good value, none of the dropped backlog

    bus.adapter.poll()  # too soon to retry
    assert len(bus.backend.receivers) == 1
    bus.wait(1.0)
    bus.adapter.poll()
    assert str(bus.adapter.link) == "up"
    assert bus.device() == (Health.DEGRADED, Quality.INVALID, Quality.INVALID)
    bus.arrive(0x501, a_measurement())
    assert bus.device() == (Health.DEGRADED, Quality.VALID, Quality.INVALID)


def test_failed_open_and_swapped_adapter_stay_down() -> None:
    bus = Bus()
    bus.backend.refuse = True
    assert not bus.adapter.open()
    bus.backend.refuse = False
    bus.backend.adapters[CHANNEL] = "usb-other"
    bus.wait(1.0)
    bus.adapter.poll()
    assert bus.adapter.link == Link.DOWN and not bus.backend.receivers


def test_unsupported_frames_and_batches_are_bounded() -> None:
    bus = Bus()
    bus.adapter.open()
    bus.receiver.messages.extend(
        [
            CanMessage(0x501, a_measurement(), extended=True),
            CanMessage(0x501, a_measurement(), remote=True),
            CanMessage(0x800, a_measurement()),
            CanMessage(0x501, bytes(9)),
        ]
    )
    bus.adapter.poll()
    assert bus.device()[1] == Quality.MISSING
    bus.receiver.messages.extend([CanMessage(0x501, a_measurement())] * 40)
    bus.adapter.poll()
    assert bus.receiver.backlog() == 8


@pytest.mark.parametrize("action", ["request", "handshake", "heartbeat"])
def test_at_bat_003_01_granted_exchange_reaches_only_the_bound_sink(
    action: str,
) -> None:
    bus = supervised()
    assert bus.grant() and bus.submit(action)
    exchange = EXCHANGES[action]
    assert bus.backend.sent == [(CHANNEL, exchange.frame_id, exchange.payload)]
    assert [s.channel for s in bus.backend.senders] == [CHANNEL]


def test_at_bat_003_01_reply_inside_window_updates_evidence_once() -> None:
    bus = supervised()
    bus.grant()
    assert bus.submit("request")
    assert not bus.submit("request") and bus.reason() == "awaiting_reply"
    bus.arrive(0x502, a_permission(faults=0))
    assert bus.device()[2] == Quality.VALID
    bus.wait(1.0)
    bus.arrive(0x502, a_permission(faults=0))  # nothing asked for this one
    charge = bus.rig.registry.snapshot().device("battery").field("charge_allowed")
    assert charge.age_s == 1.0 and not bus.faults


def test_at_bat_003_01_expired_window_is_reported_and_refreshes_nothing() -> None:
    bus = supervised()
    bus.grant()
    assert bus.submit("request")
    bus.wait(0.5)  # the deadline instant is already too late
    bus.arrive(0x502, a_permission(faults=0))
    assert bus.device()[2] == Quality.MISSING
    assert bus.adapter.link == Link.REPLY_TIMEOUT
    assert bus.faults == ["reply_timeout:request"]
    assert not bus.submit("heartbeat") and bus.reason() == "recovery_required"
    assert not bus.grant()
    assert len(bus.backend.sent) == 1


@pytest.mark.parametrize(
    ("case", "expected"),
    [
        ("no_grant", "no_grant"),
        ("expired", "grant_expired"),
        ("revoked", "no_grant"),
        ("regranted", "authorization_changed"),
        ("wrong_run", "scope_mismatch"),
        ("wrong_interface", "scope_mismatch"),
        ("altered", "undeclared_message"),
        ("closed", "recovery_required"),
    ],
)
def test_at_bat_003_01_denied_cases_submit_nothing(case: str, expected: str) -> None:
    bus = supervised()
    if case != "no_grant":
        bus.grant()
    assert bus.gate
    proposal = bus.gate.propose("heartbeat")
    assert proposal
    if case == "expired":
        bus.wait(10.0)
    elif case == "revoked":
        bus.gate.revoke()
    elif case == "regranted":
        bus.grant()
    elif case == "wrong_run":
        proposal = replace(proposal, scope=replace(SCOPE, run_id="old"))
    elif case == "wrong_interface":
        proposal = replace(proposal, scope=replace(SCOPE, interface="mock-can-b"))
    elif case == "altered":
        proposal = replace(proposal, payload=b"\xff")
    elif case == "closed":
        bus.adapter.close()
    assert not bus.gate.submit(proposal)
    assert bus.reason() == expected
    assert not bus.backend.sent


def test_at_bat_003_01_unverified_exchange_gets_no_sender() -> None:
    bus = supervised(replace(CONTRACT, verified=False))
    bus.grant()
    assert not bus.submit("heartbeat") and bus.reason() == "unverified_exchange"
    assert not bus.backend.senders and not bus.backend.sent


def test_uncertain_send_is_not_retried_and_latches() -> None:
    bus = supervised()
    bus.grant()
    bus.backend.senders[-1].fails = True
    assert not bus.submit("heartbeat") and bus.reason() == "uncertain_send"
    bus.backend.senders[-1].fails = False
    bus.adapter.poll()
    assert not bus.submit("heartbeat") and bus.reason() == "recovery_required"
    assert not bus.backend.sent


def test_reconnect_does_not_restore_a_grant() -> None:
    bus = supervised()
    bus.grant()
    bus.receiver.bus = "bus_off"
    bus.adapter.poll()
    bus.wait(1.0)
    bus.adapter.poll()
    assert bus.gate
    assert not bus.submit("heartbeat") and bus.reason() == "recovery_required"
    bus.gate.recover("test")
    assert not bus.submit("heartbeat") and bus.reason() == "no_grant"
    assert bus.grant() and bus.submit("heartbeat")


def test_application_entry_point_cannot_reach_the_adapter() -> None:
    code = (
        "import sys, multi_bms_gateway.main; "
        "sys.exit(any(m.endswith(('battery_can', 'battery_tx', 'inverter_can')) for m in sys.modules))"
    )
    assert subprocess.run([sys.executable, "-c", code], check=False).returncode == 0
