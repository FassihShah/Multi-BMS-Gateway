"""The communication worker publishes; readers only ever see finished objects."""

from dataclasses import dataclass

from ..core.aggregation import Aggregate, AggregateDecision
from ..core.clock import Clock
from ..core.models import RegistrySnapshot
from ..safety.evaluator import Decision
from ..safety.tx_policy import SubmitRecord

# A publication older than this is reported as no longer current.
CURRENT_WITHIN_S = 1.0


@dataclass(frozen=True)
class Published:
    snapshot: RegistrySnapshot
    decision: Decision | AggregateDecision
    aggregate: Aggregate | None
    profile_id: str
    replied_this_cycle: bool
    last_submission: SubmitRecord | None
    replies_sent: int
    last_reply: tuple[tuple[str, float | bool], ...] | None
    published_at_monotonic: float


class Publisher:
    def __init__(self, clock: Clock) -> None:
        self._clock = clock
        self._latest: Published | None = None
        self.worker_failed = False

    def publish(self, published: Published) -> None:
        self._latest = published  # a single reference swap

    def latest(self) -> Published | None:
        return self._latest

    def age_s(self, published: Published) -> float:
        return self._clock.monotonic() - published.published_at_monotonic

    def is_current(self, published: Published) -> bool:
        return not self.worker_failed and self.age_s(published) < CURRENT_WITHIN_S
