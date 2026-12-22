"""A process-local frame channel with no device handles."""

from queue import Empty, Queue

from ..core.clock import Clock
from ..core.models import Frame, SourceMode


class SimulationTransport:
    def __init__(self, run_id: str, clock: Clock, capacity: int = 64) -> None:
        self._run_id = run_id
        self._clock = clock
        self._frames: Queue[Frame] = Queue(maxsize=capacity)
        self._sequence = 0

    def inject(self, interface: str, frame_id: int, payload: bytes) -> None:
        """Simulator-side input. Stamps the trusted envelope; raises when full."""
        self._sequence += 1
        self._frames.put_nowait(
            Frame(
                run_id=self._run_id,
                interface=interface,
                source_mode=SourceMode.SIMULATION,
                frame_id=frame_id,
                payload=payload,
                sequence=self._sequence,
                received_at=self._clock.utc(),
                received_at_monotonic=self._clock.monotonic(),
            )
        )

    def receive(self) -> Frame | None:
        try:
            return self._frames.get_nowait()
        except Empty:
            return None
