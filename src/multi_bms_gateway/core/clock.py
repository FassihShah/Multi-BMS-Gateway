from dataclasses import dataclass
from datetime import UTC, datetime
from time import monotonic
from typing import Protocol


class Clock(Protocol):
    def monotonic(self) -> float: ...

    def utc(self) -> datetime: ...


class SystemClock:
    def monotonic(self) -> float:
        return monotonic()

    def utc(self) -> datetime:
        return datetime.now(UTC)


@dataclass
class ManualClock:
    """Advanced explicitly by scenarios and tests."""

    utc_now: datetime
    monotonic_now: float = 0.0

    def monotonic(self) -> float:
        return self.monotonic_now

    def utc(self) -> datetime:
        return self.utc_now
