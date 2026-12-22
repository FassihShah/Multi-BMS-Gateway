from collections.abc import Callable
from dataclasses import dataclass
from queue import Queue
from time import monotonic


@dataclass(frozen=True)
class StartupEvent:
    received_at_monotonic: float


class SimulationTransport:
    """A process-local event channel with no device handles."""

    def __init__(self, clock: Callable[[], float] = monotonic) -> None:
        self._clock = clock
        self._events: Queue[StartupEvent] = Queue(maxsize=1)

    def start(self) -> None:
        self._events.put_nowait(StartupEvent(self._clock()))

    def receive(self) -> StartupEvent:
        return self._events.get_nowait()
