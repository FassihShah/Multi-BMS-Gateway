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


def supported_frame(message: CanMessage) -> bool:
    """Classic standard data frames only. No profile needs anything else yet."""
    return (
        not (message.extended or message.remote)
        and 0 <= message.frame_id <= 0x7FF
        and len(message.payload) <= 8
    )


class MisboundInterface(ValueError):
    pass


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


def check_binding(
    backend: CanBackend, channel: str, adapter_id: str, other_channel: str | None
) -> None:
    """Uses identification only, so a wrong channel is never opened."""
    found = backend.identify(channel)
    if found != adapter_id:
        raise MisboundInterface("channel is not the expected adapter")
    if other_channel is not None:
        other = backend.identify(other_channel)
        if other is None or other == found:
            raise MisboundInterface("other endpoint is unknown or aliased")
