"""Where the output gate can deliver: the process-local peer, or a CAN sender."""

from dataclasses import dataclass, field

from .can import CanSender


@dataclass
class InProcessSink:
    """Process-local inverter channel with a synthetic peer on the far side."""

    connected: bool = True
    received: list[tuple[int, bytes]] = field(default_factory=list)

    def accepts(self, frame_id: int, payload: bytes) -> bool:
        return True

    def send(self, frame_id: int, payload: bytes) -> None:
        self.received.append((frame_id, payload))
        del self.received[:-1000]  # bounded for long-running simulation


@dataclass
class CanSink:
    """One inverter channel. It can send only while the adapter lends a sender."""

    channel: str
    frame_ids: frozenset[int]
    sender: CanSender | None = None
    uncertain: bool = False

    @property
    def connected(self) -> bool:
        return self.sender is not None and not self.uncertain

    def accepts(self, frame_id: int, payload: bytes) -> bool:
        return frame_id in self.frame_ids and len(payload) <= 8

    def send(self, frame_id: int, payload: bytes) -> None:
        assert self.sender is not None
        try:
            self.sender.send(frame_id, payload)
        except OSError:
            self.uncertain = True
            raise
