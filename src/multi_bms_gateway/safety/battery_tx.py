"""The only path to a battery-side send. Separate from all inverter authority.

A grant and its latch live in memory only, so a restart starts disarmed. The
application builds none of this; only the mock harness does.
"""

from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Literal

from ..core.clock import Clock
from ..interfaces.can import CanSender


@dataclass(frozen=True)
class Exchange:
    kind: Literal["request", "handshake", "heartbeat"]
    frame_id: int
    payload: bytes
    reply_frame_id: int | None = None
    reply_window_s: float | None = None

    def __post_init__(self) -> None:
        if (self.reply_frame_id is None) != (self.reply_window_s is None):
            raise ValueError("a reply needs both a frame id and a window")
        if self.reply_window_s is not None and not self.reply_window_s > 0:
            raise ValueError("reply window must be positive")


@dataclass(frozen=True)
class ExchangeContract:
    """Messages a battery profile declares. `verified` needs device evidence."""

    profile_id: str
    verified: bool = False
    exchanges: Mapping[str, Exchange] = field(default_factory=dict)


@dataclass(frozen=True)
class BatteryScope:
    run_id: str
    device_id: str
    interface: str
    profile_id: str


@dataclass(frozen=True)
class BatteryGrant:
    scope: BatteryScope
    expires_at_monotonic: float
    approval_ref: str


@dataclass(frozen=True)
class BatteryProposal:
    scope: BatteryScope
    action: str
    frame_id: int
    payload: bytes
    authorization: int  # session generation when the message was prepared


@dataclass(frozen=True)
class BatterySubmit:
    action: str
    submitted: bool
    reason: str
    at_monotonic: float


class BatteryGate:
    def __init__(
        self,
        scope: BatteryScope,
        clock: Clock,
        contract: ExchangeContract | None = None,
    ) -> None:
        self.scope = scope
        self.contract = contract
        self.latched: str | None = None
        self.generation = 0
        self._clock = clock
        self._grant: BatteryGrant | None = None
        self._sender: CanSender | None = None
        self._pending: dict[int, tuple[str, float]] = {}  # reply id -> deadline
        self._records: deque[BatterySubmit] = deque(maxlen=100)

    @property
    def records(self) -> tuple[BatterySubmit, ...]:
        return tuple(self._records)

    @property
    def can_transmit(self) -> bool:
        return self.contract is not None and self.contract.verified

    def bind(self, sender: CanSender) -> None:
        if not self.can_transmit:
            raise ValueError("an unverified exchange gets no send capability")
        self._sender = sender

    def unbind(self) -> None:
        sender, self._sender = self._sender, None
        self._pending.clear()
        if sender:
            sender.close()

    def activate(self, grant: BatteryGrant) -> bool:
        if (
            grant.scope != self.scope
            or self.latched is not None
            or self._clock.monotonic() >= grant.expires_at_monotonic
        ):
            return False
        self._grant = grant
        self.generation += 1
        return True

    def revoke(self) -> None:
        self._grant = None
        self.generation += 1

    def fault(self, why: str) -> None:
        if self.latched is None:
            self.latched = why
            self.revoke()

    def recover(self, approval_ref: str) -> None:
        """Clears the latch only. A new grant is still needed."""
        self.latched = None
        self.revoke()

    def propose(self, action: str) -> BatteryProposal | None:
        exchange = self.contract.exchanges.get(action) if self.contract else None
        if exchange is None:
            return None
        return BatteryProposal(
            self.scope, action, exchange.frame_id, exchange.payload, self.generation
        )

    def submit(self, proposal: BatteryProposal) -> bool:
        reason = self._denial(proposal)
        if reason is None:
            reason = self._send(proposal)
        submitted = reason is None
        self._records.append(
            BatterySubmit(
                proposal.action,
                submitted,
                reason or "submitted",
                self._clock.monotonic(),
            )
        )
        return submitted

    def _send(self, proposal: BatteryProposal) -> str | None:
        assert self._sender is not None and self.contract is not None
        exchange = self.contract.exchanges[proposal.action]
        try:
            self._sender.send(proposal.frame_id, proposal.payload)
        except OSError:
            # It may or may not have left. Never retried automatically.
            self.fault("uncertain_send")
            return "uncertain_send"
        if exchange.reply_frame_id is not None:
            assert exchange.reply_window_s is not None
            self._pending[exchange.reply_frame_id] = (
                proposal.action,
                self._clock.monotonic() + exchange.reply_window_s,
            )
        return None

    def _denial(self, proposal: BatteryProposal) -> str | None:
        if self.contract is None or not self.contract.verified:
            return "unverified_exchange"
        exchange = self.contract.exchanges.get(proposal.action)
        if exchange is None or (exchange.frame_id, exchange.payload) != (
            proposal.frame_id,
            proposal.payload,
        ):
            return "undeclared_message"
        if proposal.scope != self.scope:
            return "scope_mismatch"
        if self.latched is not None:
            return "recovery_required"
        if self._sender is None:
            return "no_send_capability"
        if self._grant is None:
            return "no_grant"
        # At the expiry instant the grant is over.
        if self._clock.monotonic() >= self._grant.expires_at_monotonic:
            return "grant_expired"
        if proposal.authorization != self.generation:
            return "authorization_changed"
        if exchange.reply_frame_id in self._pending:
            return "awaiting_reply"
        return None

    def is_reply_id(self, frame_id: int) -> bool:
        return self.contract is not None and any(
            e.reply_frame_id == frame_id for e in self.contract.exchanges.values()
        )

    def accept_reply(self, frame_id: int) -> bool:
        """True only for a reply that answers a request inside its window."""
        pending = self._pending.get(frame_id)
        if pending is None or self._clock.monotonic() >= pending[1]:
            return False
        del self._pending[frame_id]
        return True

    def expired_replies(self) -> tuple[str, ...]:
        now = self._clock.monotonic()
        late = [i for i, (_, until) in self._pending.items() if now >= until]
        return tuple(self._pending.pop(i)[0] for i in late)
