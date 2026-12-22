"""Battery-side CAN adapter: binding, capability, link health and recovery.

It works against the backend protocol in `can.py`. Only a fake backend exists,
so nothing here shows how a real adapter or battery behaves.
"""

from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from typing import Literal

from ..core.clock import Clock
from ..core.models import Frame, SourceMode
from ..core.registry import Registry
from ..safety.battery_tx import BatteryGate
from .can import CanBackend, CanMessage, CanReceiver


class Link(StrEnum):
    DOWN = "down"
    UP = "up"
    REPLY_TIMEOUT = "reply_timeout"


@dataclass(frozen=True)
class BatteryBinding:
    channel: str
    adapter_id: str  # the physical adapter this channel must resolve to
    mode: Literal["monitoring", "supervised"] = "monitoring"
    inverter_channel: str | None = None


class MisboundInterface(ValueError):
    pass


class BatteryCanAdapter:
    def __init__(
        self,
        binding: BatteryBinding,
        backend: CanBackend,
        registry: Registry,
        clock: Clock,
        run_id: str,
        source_mode: SourceMode,
        gate: BatteryGate | None = None,
        on_fault: Callable[[str], None] | None = None,
        max_batch: int = 32,
        max_backlog: int = 64,
        retry_s: float = 1.0,
    ) -> None:
        if binding.mode == "monitoring" and gate is not None:
            raise ValueError("monitoring has no send capability")
        if gate is not None and gate.scope.interface != binding.channel:
            raise MisboundInterface("send gate is bound to another channel")
        self._binding = binding
        self._backend = backend
        self._registry = registry
        self._clock = clock
        self._run_id = run_id
        self._source_mode = source_mode
        self._gate = gate
        self._on_fault = on_fault
        self._max_batch = max_batch
        self._max_backlog = max_backlog
        self._retry_s = retry_s
        self._receiver: CanReceiver | None = None
        self._sequence = 0
        self._retry_at = 0.0
        self.link = Link.DOWN
        self.history: deque[tuple[float, str]] = deque(maxlen=200)
        self._check_binding()

    def _check_binding(self) -> None:
        """Uses identification only, so a wrong channel is never opened."""
        binding = self._binding
        found = self._backend.identify(binding.channel)
        if found != binding.adapter_id:
            raise MisboundInterface("battery channel is not the expected adapter")
        if binding.inverter_channel is None:
            if binding.mode == "supervised":
                raise MisboundInterface("supervised mode must name the inverter")
            return
        other = self._backend.identify(binding.inverter_channel)
        if other is None or other == found:
            raise MisboundInterface("inverter channel is unknown or aliased")

    def open(self) -> bool:
        if self._receiver is not None:
            return True
        self._retry_at = self._clock.monotonic() + self._retry_s
        binding = self._binding
        try:
            self._check_binding()
            receiver = self._backend.open_receiver(
                binding.channel, listen_only=binding.mode == "monitoring"
            )
        except (OSError, MisboundInterface) as error:
            self._note(f"open_failed:{type(error).__name__}")
            return False
        if self._gate and self._gate.can_transmit:
            try:
                self._gate.bind(self._backend.open_sender(binding.channel))
            except OSError:
                receiver.close()
                self._note("open_failed:sender")
                return False
        self._receiver = receiver
        self.link = Link.UP
        self._note("opened")
        return True

    def close(self) -> None:
        if self._receiver is not None:
            self._down("closed")

    def poll(self) -> None:
        """One bounded turn of the communication worker."""
        if self._receiver is None:
            if self._clock.monotonic() >= self._retry_at:
                self.open()
            return
        try:
            problem = self._read(self._receiver)
        except OSError:
            problem = "io_error"
        if problem:
            self._down(problem)
            return
        if self._gate:
            for action in self._gate.expired_replies():
                # No reviewed rule says this is harmless, so authority ends.
                self.link = Link.REPLY_TIMEOUT
                self._fault(f"reply_timeout:{action}")

    def _read(self, receiver: CanReceiver) -> str | None:
        state = receiver.state()
        if state != "ok":
            return state
        # An unknown backlog is dropped, never drained into "current" data.
        if receiver.backlog() > self._max_backlog:
            return "backlog"
        for _ in range(self._max_batch):
            message = receiver.receive()
            if message is None:
                break
            self._accept(message)
        return None

    def _accept(self, message: CanMessage) -> None:
        if (
            message.extended
            or message.remote
            or not 0 <= message.frame_id <= 0x7FF
            or len(message.payload) > 8
        ):
            self._note("discarded:unsupported_frame_format")
            return
        if self._gate and self._gate.is_reply_id(message.frame_id):
            if not self._gate.accept_reply(message.frame_id):
                self._note("discarded:unsolicited_or_late_reply")
                return
            self.link = Link.UP
        self._sequence += 1
        self._registry.ingest(
            Frame(
                run_id=self._run_id,
                interface=self._binding.channel,
                source_mode=self._source_mode,
                frame_id=message.frame_id,
                payload=message.payload,
                sequence=self._sequence,
                received_at=self._clock.utc(),
                received_at_monotonic=self._clock.monotonic(),
            )
        )

    def _down(self, why: str) -> None:
        receiver, self._receiver = self._receiver, None
        self.link = Link.DOWN
        self._retry_at = self._clock.monotonic() + self._retry_s
        self._registry.link_lost(self._binding.channel)
        self._fault(why)
        try:
            if receiver:
                receiver.close()
            if self._gate:
                self._gate.unbind()
        except OSError:
            self._note("close_failed")

    def _fault(self, why: str) -> None:
        self._note(why)
        if self._gate:
            self._gate.fault(why)
        if self._on_fault:
            self._on_fault(why)

    def _note(self, event: str) -> None:
        self.history.append((self._clock.monotonic(), event))
