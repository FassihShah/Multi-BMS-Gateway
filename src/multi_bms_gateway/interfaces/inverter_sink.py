"""Process-local inverter channel with a synthetic peer on the far side."""

from dataclasses import dataclass, field


@dataclass
class InProcessSink:
    connected: bool = True
    received: list[tuple[int, bytes]] = field(default_factory=list)

    def send(self, frame_id: int, payload: bytes) -> None:
        self.received.append((frame_id, payload))
