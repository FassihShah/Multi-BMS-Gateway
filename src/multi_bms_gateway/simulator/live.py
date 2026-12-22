"""Real-time simulation loop: the only thread that writes gateway state."""

import logging
from dataclasses import asdict
from threading import Event

from ..core.clock import Clock
from ..core.registry import Registry
from ..core.virtual_bms import AggregateBms, VirtualBms
from ..diagnostics.recorder import EventRecorder
from ..diagnostics.snapshots import Published, Publisher
from ..drivers.inverter_synthetic import SyntheticInverterProfile
from ..drivers.inverter_synthetic_aggregate import SyntheticAggregateProfile
from ..interfaces.inverter_sink import InProcessSink
from ..interfaces.simulated import SimulationTransport
from .scenario import EMITTERS

TICK_S = 0.25


class LiveSimulation:
    """Every battery reports each tick; permissions stop after a set time."""

    def __init__(
        self,
        devices: list[tuple[str, str]],
        clock: Clock,
        transport: SimulationTransport,
        registry: Registry,
        virtual_bms: VirtualBms | AggregateBms,
        profile: SyntheticInverterProfile | SyntheticAggregateProfile,
        sink: InProcessSink,
        publisher: Publisher,
        permissions_for_s: float,
        recorder: EventRecorder | None = None,
    ) -> None:
        self._devices = devices
        self._clock = clock
        self._transport = transport
        self._registry = registry
        self._virtual_bms = virtual_bms
        self._profile = profile
        self._sink = sink
        self._publisher = publisher
        self._permissions_for_s = permissions_for_s
        self._started = clock.monotonic()
        self._replies_sent = 0
        self._recorder = recorder

    def tick(self) -> None:
        permissions = self._clock.monotonic() - self._started < self._permissions_for_s
        for interface, profile in self._devices:
            measurements, permit = EMITTERS[profile]
            measurements(self._transport, interface)
            if permissions:
                permit(self._transport, interface)
        while (frame := self._transport.receive()) is not None:
            self._registry.ingest(frame)
        decision, submitted = self._virtual_bms.respond()
        self._replies_sent += submitted
        last_reply = None
        if self._sink.received:
            reply = self._profile.decode(self._sink.received[-1][1])
            last_reply = tuple(asdict(reply).items())
        records = self._virtual_bms.gate.records
        composed = None
        if isinstance(self._virtual_bms, AggregateBms):
            composed = self._virtual_bms.view()
        published = Published(
            snapshot=self._registry.snapshot(),
            decision=decision,
            aggregate=composed,
            profile_id=self._profile.profile_id,
            replied_this_cycle=submitted,
            last_submission=records[-1] if records else None,
            replies_sent=self._replies_sent,
            last_reply=last_reply,
            published_at_monotonic=self._clock.monotonic(),
        )
        self._publisher.publish(published)
        if self._recorder:
            self._recorder.observe(published)

    def run(self, stop: Event) -> None:
        try:
            while not stop.is_set():
                self.tick()
                stop.wait(TICK_S)
        except Exception:
            self._publisher.worker_failed = True
            logging.getLogger(__name__).exception("simulation worker stopped")
