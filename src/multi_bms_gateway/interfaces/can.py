"""What a CAN backend has to offer. No hardware backend ships in this package.

Receive and send are separate objects, so a receive-only run holds nothing that
can transmit.
"""

from dataclasses import dataclass
from typing import Literal, Protocol

BusState = Literal["ok", "bus_off", "overrun"]


@dataclass(frozen=True)
class CanMessage:
    frame_id: int
    payload: bytes
    extended: bool = False
    remote: bool = False


class CanReceiver(Protocol):
    def receive(self) -> CanMessage | None: ...

    def backlog(self) -> int:
        """Messages already waiting to be read."""
        ...

    def state(self) -> BusState: ...

    def close(self) -> None: ...


class CanSender(Protocol):
    def send(self, frame_id: int, payload: bytes) -> None: ...

    def close(self) -> None: ...


class CanBackend(Protocol):
    def identify(self, channel: str) -> str | None:
        """Physical adapter behind a channel name, found without opening it."""
        ...

    def open_receiver(self, channel: str, listen_only: bool) -> CanReceiver: ...

    def open_sender(self, channel: str) -> CanSender: ...
