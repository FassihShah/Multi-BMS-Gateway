"""Turns the selected battery's decision into a gated inverter reply."""

from collections import deque
from collections.abc import Mapping

from ..drivers.base import AggregateProfile, InverterProfile
from ..interfaces.inverter_sink import InProcessSink
from ..safety.evaluator import Decision, SafetyState, evaluate
from ..safety.tx_policy import OutputGate, Proposal
from .aggregation import Aggregate, AggregateDecision, aggregate
from .models import FieldGroup
from .registry import Registry


class VirtualBms:
    def __init__(
        self,
        registry: Registry,
        source_device_id: str,
        profile: InverterProfile,
        sink: InProcessSink,
    ) -> None:
        self._registry = registry
        self._source_device_id = source_device_id
        self._profile = profile
        self.gate = OutputGate(sink, self.decision)
        self.transitions: deque[tuple[SafetyState | None, SafetyState]] = deque(
            maxlen=100
        )
        self._state: SafetyState | None = None

    def decision(self) -> Decision:
        return evaluate(self._registry.snapshot(), self._source_device_id)

    def propose(self) -> tuple[Decision, Proposal | None]:
        decision = self.decision()
        if decision.state != self._state:
            self.transitions.append((self._state, decision.state))
            self._state = decision.state
        payload = self._profile.encode(decision)
        if payload is None:
            return decision, None
        return decision, Proposal(decision, self._profile.frame_id, payload)

    def respond(self) -> tuple[Decision, bool]:
        decision, proposal = self.propose()
        return decision, proposal is not None and self.gate.submit(proposal)


class AggregateBms:
    """Same gate, fed by the composed decision of a fixed set of batteries."""

    def __init__(
        self,
        registry: Registry,
        members: tuple[str, ...],
        capacities: Mapping[str, float],
        freshness_s: Mapping[FieldGroup, float],
        profile: AggregateProfile,
        sink: InProcessSink,
    ) -> None:
        self._registry = registry
        self._members = members
        self._capacities = dict(capacities)
        self._freshness_s = dict(freshness_s)
        self._profile = profile
        self.gate = OutputGate(sink, self.decision)

    def view(self) -> Aggregate:
        return aggregate(
            self._registry.snapshot(),
            self._members,
            self._capacities,
            self._freshness_s,
        )

    def decision(self) -> AggregateDecision:
        return self.view().decision

    def propose(self) -> tuple[AggregateDecision, Proposal | None]:
        decision = self.decision()
        payload = self._profile.encode(decision)
        if payload is None:
            return decision, None
        return decision, Proposal(decision, self._profile.frame_id, payload)

    def respond(self) -> tuple[AggregateDecision, bool]:
        decision, proposal = self.propose()
        return decision, proposal is not None and self.gate.submit(proposal)
