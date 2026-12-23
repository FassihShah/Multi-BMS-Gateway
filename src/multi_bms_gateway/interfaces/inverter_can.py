"""Inverter-side CAN adapter: binding, inbound requests, link health, recovery.

It never sends. It lends a sender to a `CanSink`, which only the output gate
uses. Only a fake backend exists, so no real inverter behaviour is shown here.
"""

from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from ..core.clock import Clock
from ..safety.session import Session
from .can import (
    CanBackend,
    CanMessage,
    CanReceiver,
    MisboundInterface,
    check_binding,
    supported_frame,
)
from .inverter_sink import CanSink


@dataclass(frozen=True)
class InverterBinding:
    channel: str
    adapter_id: str  # the physical adapter this channel must resolve to
    battery_channel: str
    mode: Literal["listen", "supervised"] = "listen"


@dataclass(frozen=True)
class InverterContract:
    """What an inverter profile declares. `verified` needs device evidence."""

    request_frame_id: int
    request_payload: bytes
    reply_frame_ids: frozenset[int]
    verified: bool = False


class InverterCanAdapter:
    def __init__(
        self,
        binding: InverterBinding,
        backend: CanBackend,
        clock: Clock,
        contract: InverterContract,
        session: Session | None = None,
        on_request: Callable[[], None] | None = None,
        max_batch: int = 32,
        max_backlog: int = 64,
        retry_s: float = 1.0,
    ) -> None:
        if binding.mode == "listen" and session is not None:
            raise ValueError("listen mode has no send capability")
        if binding.mode == "supervised" and (
            session is None or session.scope.interface != binding.channel
        ):
            raise MisboundInterface("session is bound to another channel")
        self._binding = binding
        self._backend = backend
        self._clock = clock
        self._contract = contract
        self._session = session
        self._on_request = on_request
        self._max_batch = max_batch
        self._max_backlog = max_backlog
        self._retry_s = retry_s
        self._receiver: CanReceiver | None = None
        self._retry_at = 0.0
        self.sink = CanSink(binding.channel, contract.reply_frame_ids)
        self.history: deque[tuple[float, str]] = deque(maxlen=200)
        self._check_binding()

    @property
    def up(self) -> bool:
        return self._receiver is not None

    def _check_binding(self) -> None:
        binding = self._binding
        check_binding(
            self._backend,
            binding.channel,
            binding.adapter_id,
            binding.battery_channel,
        )

    def open(self) -> bool:
        if self._receiver is not None:
            return True
        self._retry_at = self._clock.monotonic() + self._retry_s
        binding = self._binding
        send = binding.mode == "supervised" and self._contract.verified
        try:
            self._check_binding()
            receiver = self._backend.open_receiver(
                binding.channel, listen_only=not send
            )
        except (OSError, MisboundInterface) as error:
            self._note(f"open_failed:{type(error).__name__}")
            return False
        if send:
            try:
                self.sink.sender = self._backend.open_sender(binding.channel)
            except OSError:
                receiver.close()
                self._note("open_failed:sender")
                return False
        self.sink.uncertain = False
        self._receiver = receiver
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

    def _read(self, receiver: CanReceiver) -> str | None:
        if self.sink.uncertain:
            return "uncertain_send"
        state = receiver.state()
        if state != "ok":
            return state
        # Old requests are dropped, never answered late.
        if receiver.backlog() > self._max_backlog:
            return "backlog"
        for _ in range(self._max_batch):
            message = receiver.receive()
            if message is None:
                break
            self._accept(message)
            if self.sink.uncertain:
                return "uncertain_send"
        return None

    def _accept(self, message: CanMessage) -> None:
        if not supported_frame(message):
            self._note("discarded:unsupported_frame_format")
        elif (message.frame_id, message.payload) != (
            self._contract.request_frame_id,
            self._contract.request_payload,
        ):
            self._note("discarded:undeclared_request")
        elif self.sink.sender is None or self._on_request is None:
            self._note("request_ignored:no_send_capability")
        else:
            self._on_request()

    def _down(self, why: str) -> None:
        receiver, self._receiver = self._receiver, None
        sender, self.sink.sender = self.sink.sender, None
        self._retry_at = self._clock.monotonic() + self._retry_s
        self._note(why)
        if self._session:
            # Reopening must not find any authority left behind.
            self._session.fault(why)
            self._session.revoke(why)
        for port in (receiver, sender):
            try:
                if port:
                    port.close()
            except OSError:
                self._note("close_failed")

    def _note(self, event: str) -> None:
        self.history.append((self._clock.monotonic(), event))
