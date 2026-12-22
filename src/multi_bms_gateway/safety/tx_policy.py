"""The only path to an inverter sink. Authority is rechecked at submission."""

from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from ..interfaces.inverter_sink import InProcessSink
from .evaluator import Decision
from .session import Role, Session


class Authority(Protocol):
    """Any frozen decision the gate can recheck by equality."""

    @property
    def run_id(self) -> str: ...

    @property
    def device_revision(self) -> int: ...

    @property
    def may_reply(self) -> bool: ...


@dataclass(frozen=True)
class Proposal:
    decision: Authority
    frame_id: int
    payload: bytes
    role: Role = "normal"
    authorization: int = 0  # session generation when the payload was encoded


@dataclass(frozen=True)
class SubmitRecord:
    submitted: bool
    reason: str
    run_id: str
    device_revision: int


class OutputGate:
    """M0 accepts only the in-process sink; no physical sink type exists."""

    def __init__(
        self,
        sink: InProcessSink,
        current_decision: Callable[[], Authority],
        max_records: int = 100,
        session: Session | None = None,
    ) -> None:
        if type(sink) is not InProcessSink:
            raise TypeError("only the in-process sink is permitted")
        self._sink = sink
        self._current_decision = current_decision
        # Supervised policy. Without it no fault response can be sent at all.
        self._session = session
        self._records: deque[SubmitRecord] = deque(maxlen=max_records)

    @property
    def records(self) -> tuple[SubmitRecord, ...]:
        return tuple(self._records)

    def submit(self, proposal: Proposal) -> bool:
        reason = self._denial(proposal)
        if reason is None:
            self._sink.send(proposal.frame_id, proposal.payload)
            if self._session:
                self._session.sent(proposal.role)
        self._records.append(
            SubmitRecord(
                submitted=reason is None,
                reason=reason or "submitted",
                run_id=proposal.decision.run_id,
                device_revision=proposal.decision.device_revision,
            )
        )
        return reason is None

    def _denial(self, proposal: Proposal) -> str | None:
        proposed = proposal.decision
        if not self._sink.connected:
            if self._session:
                self._session.fault("link_down")
            return "link_down"
        current = self._current_decision()
        if current.run_id != proposed.run_id:
            return "wrong_run"
        if self._session:
            reason = self._session_denial(self._session, proposal, current)
            if reason:
                return reason
        elif proposal.role != "normal":
            return "no_fault_policy"
        # A fault response is defined by the policy, not by battery evidence.
        if proposal.role == "normal" and not current.may_reply:
            return "no_current_authority"
        # Covers expiry, new updates, faults and any other change since encoding.
        if current != proposed:
            return "decision_changed"
        return None

    def _session_denial(
        self, session: Session, proposal: Proposal, current: Authority
    ) -> str | None:
        # Supervised sends are defined for one named battery, not an aggregate.
        if not isinstance(current, Decision):
            return "unsupported_decision"
        return session.denial(
            role=proposal.role,
            run_id=current.run_id,
            source_device_id=current.source_device_id,
            source_mode=current.source_mode,
            profile_id=current.profile_id or "",
            state=current.state,
            generation=proposal.authorization,
            frame_id=proposal.frame_id,
            payload=proposal.payload,
        )
