"""Run-scoped authorization for supervised sends, kept in memory only.

Nothing in the application builds a session. It is exercised in an isolated
harness with the in-process sink as a spy; bench operation is not enabled.
"""

from collections import deque
from dataclasses import dataclass
from typing import Literal

from ..core.clock import Clock
from .evaluator import SafetyState

Role = Literal["normal", "fault_response"]


@dataclass(frozen=True)
class Scope:
    """Everything a grant is bound to. A send must match all of it."""

    run_id: str
    source_device_id: str
    interface: str
    profile_id: str


@dataclass(frozen=True)
class Grant:
    scope: Scope
    role: Role
    expires_at_monotonic: float
    approval_ref: str


@dataclass(frozen=True)
class FaultResponse:
    """The one message a verified failure policy would define."""

    frame_id: int
    payload: bytes


class Session:
    """Starts disarmed. A restart makes a new one, so nothing carries over."""

    def __init__(
        self,
        scope: Scope,
        clock: Clock,
        source_mode: str,
        fault_response: FaultResponse | None = None,
    ) -> None:
        self.scope = scope
        self.source_mode = source_mode  # the only provenance that may send
        self._clock = clock
        self._fault_response = fault_response
        self._grants: dict[Role, Grant] = {}
        self._response_sent = False
        self.latched: str | None = None
        self.generation = 0
        self.history: deque[tuple[float, str]] = deque(maxlen=200)

    def activate(self, grant: Grant) -> bool:
        reason = None
        if grant.scope != self.scope:
            reason = "scope_mismatch"
        elif self._clock.monotonic() >= grant.expires_at_monotonic:
            reason = "expired"
        elif grant.role == "normal" and self.latched is not None:
            reason = "recovery_required"
        if reason:
            self._note(f"activation_refused:{reason}")
            return False
        self._grants[grant.role] = grant
        self._change(f"activated:{grant.role}")
        return True

    def revoke(self, why: str = "operator") -> None:
        self._grants.clear()
        self._change(f"revoked:{why}")

    def fault(self, why: str) -> None:
        """End ordinary authority until someone recovers it explicitly."""
        if self.latched is None:
            self.latched = why
            self._grants.pop("normal", None)
            self._change(f"latched:{why}")

    def recover(self, approval_ref: str) -> None:
        """Clears the latch only. A new grant is still needed."""
        self._grants.clear()
        self.latched = None
        self._response_sent = False
        self._change(f"recovered:{approval_ref}")

    def denial(
        self,
        *,
        role: Role,
        run_id: str,
        source_device_id: str | None,
        source_mode: str,
        profile_id: str,
        state: SafetyState,
        generation: int,
        frame_id: int,
        payload: bytes,
    ) -> str | None:
        if state == SafetyState.FAULTED:
            self.fault("native_fault")
        scope = self.scope
        if run_id != scope.run_id:
            return "wrong_run"
        if source_device_id != scope.source_device_id:
            return "wrong_source"
        if source_mode != self.source_mode:
            return "source_not_permitted"
        if profile_id != scope.profile_id:
            return "wrong_profile"
        if role == "fault_response":
            if self._fault_response is None:
                return "no_fault_policy"
            if self.latched is None:
                return "no_active_fault"
            if self._response_sent:
                return "response_already_sent"
            if FaultResponse(frame_id, payload) != self._fault_response:
                return "not_the_defined_response"
        elif self.latched is not None:
            return "recovery_required"
        grant = self._grants.get(role)
        if grant is None:
            return "no_grant"
        # At the expiry instant the grant is over.
        if self._clock.monotonic() >= grant.expires_at_monotonic:
            return "grant_expired"
        if generation != self.generation:
            return "authorization_changed"
        return None

    def sent(self, role: Role) -> None:
        if role == "fault_response":
            self._response_sent = True
        self._note(f"sent:{role}")

    def uncertain(self, role: Role) -> None:
        """A send may have left. Spend it, latch and drop every grant."""
        self.sent(role)
        self.fault("uncertain_send")
        self.revoke("uncertain_send")

    def _change(self, event: str) -> None:
        self.generation += 1
        self._note(event)

    def _note(self, event: str) -> None:
        self.history.append((self._clock.monotonic(), event))
