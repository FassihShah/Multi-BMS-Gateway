"""Turns changes between published snapshots into events."""

from typing import Literal

from ..core.clock import Clock
from ..core.models import Rejection
from ..safety.evaluator import Direction
from .event_store import Event, EventWriter
from .snapshots import Published


class EventRecorder:
    def __init__(self, writer: EventWriter, run_id: str, clock: Clock) -> None:
        self._writer = writer
        self._run_id = run_id
        self._clock = clock
        self._count = 0
        self._previous: Published | None = None

    def record(
        self,
        reason: str,
        severity: Literal["info", "warning", "error"] = "info",
        device_id: str | None = None,
        revision: int = 0,
        mode: str = "simulation",
        **details: str,
    ) -> None:
        self._count += 1
        self._writer.put(
            Event(
                event_id=f"{self._run_id}-{self._count}",
                at=self._clock.utc(),
                run_id=self._run_id,
                revision=revision,
                device_id=device_id,
                mode=mode,
                severity=severity,
                reason=reason,
                details=details,
            )
        )

    def observe(self, published: Published) -> None:
        """Called by the communication worker; only changes are recorded."""
        previous, self._previous = self._previous, published
        snapshot, decision = published.snapshot, published.decision
        revision = snapshot.revision

        old_state = previous.decision.state if previous else None
        if decision.state != old_state:
            self.record(
                "safety_state_changed",
                "info" if decision.state in ("ready", "initializing") else "warning",
                revision=revision,
                **{"from": old_state or "none", "to": decision.state},
                charge_reasons=_reasons(decision.charge),
                discharge_reasons=_reasons(decision.discharge),
            )

        health = (
            {d.device_id: d.health for d in previous.snapshot.devices}
            if previous
            else {}
        )
        for device in snapshot.devices:
            if health.get(device.device_id) != device.health:
                self.record(
                    "device_health_changed",
                    "info" if device.health == "healthy" else "warning",
                    device.device_id,
                    revision,
                    **{
                        "from": health.get(device.device_id, "none"),
                        "to": device.health,
                    },
                )

        if previous is None or previous.replied_this_cycle != (
            published.replied_this_cycle
        ):
            self.record(
                "replies_started"
                if published.replied_this_cycle
                else "replies_withheld",
                revision=revision,
            )

        for rejection in _new(
            previous.snapshot.rejections if previous else (), snapshot.rejections
        ):
            self.record(
                "frame_rejected", "warning", revision=revision, outcome=rejection.reason
            )

        submission = published.last_submission
        if (
            submission is not None
            and not submission.submitted
            and (previous is None or previous.last_submission is not submission)
        ):
            self.record(
                "output_denied", "warning", revision=revision, outcome=submission.reason
            )


def _reasons(direction: Direction) -> str:
    return ",".join(direction.reasons)


def _new(
    old: tuple[Rejection, ...], current: tuple[Rejection, ...]
) -> tuple[Rejection, ...]:
    """Entries added to a bounded log since the previous look."""
    if old:
        for index in range(len(current) - 1, -1, -1):
            if current[index] is old[-1]:
                return current[index + 1 :]
    return current
