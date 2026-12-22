from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from helpers import Rig

from multi_bms_gateway.api.app import create_app
from multi_bms_gateway.api.events import Events, ExportPolicy
from multi_bms_gateway.core.virtual_bms import VirtualBms
from multi_bms_gateway.diagnostics.event_store import (
    Event,
    EventStore,
    EventWriter,
)
from multi_bms_gateway.diagnostics.recorder import EventRecorder
from multi_bms_gateway.diagnostics.snapshots import Publisher
from multi_bms_gateway.drivers.inverter_synthetic import SyntheticInverterProfile
from multi_bms_gateway.interfaces.inverter_sink import InProcessSink
from multi_bms_gateway.simulator.live import LiveSimulation

SECRET = "test-export-credential-123"
MARKER = "RESTRICTED vendor payload DE AD BE EF"


class Bench:
    def __init__(
        self,
        database: Path,
        max_rows: int = 100,
        credential: str | None = SECRET,
        max_export_rows: int = 50,
        per_minute: int = 100,
        queue: int = 1000,
    ) -> None:
        self.rig = Rig(("sim-A", "sim-a", "synthetic-a-v1"))
        clock = self.rig.clock
        self.store = EventStore(database, max_rows, 3600, clock.utc)
        self.writer = EventWriter(self.store, queue)
        self.recorder = EventRecorder(self.writer, "run", clock)
        events = Events(
            self.store,
            self.writer,
            ExportPolicy(credential, max_export_rows, 100_000, 3600, per_minute),
            EventRecorder(self.writer, "run-api", clock),
            clock,
        )
        sink = InProcessSink()
        profile = SyntheticInverterProfile()
        self.publisher = Publisher(clock)
        self.simulation = LiveSimulation(
            [("sim-a", "synthetic-a-v1")],
            clock,
            self.rig.transport,
            self.rig.registry,
            VirtualBms(self.rig.registry, "sim-A", profile, sink),
            profile,
            sink,
            self.publisher,
            1.0,
            self.recorder,
        )
        self.client = TestClient(
            create_app(self.publisher, events), base_url="http://127.0.0.1"
        )

    def seed(self, count: int) -> None:
        for index in range(count):
            self.recorder.record("seeded", revision=index)
        self.writer.write_pending()

    def export(self, credential: str | None = SECRET, seconds: int = 60) -> Any:
        now = self.rig.clock.utc()
        return self.client.get(
            "/api/v1/events/export",
            params={
                "start": (now - timedelta(seconds=seconds)).isoformat(),
                "end": (now + timedelta(seconds=1)).isoformat(),
            },
            headers={}
            if credential is None
            else {"authorization": f"Bearer {credential}"},
        )

    def revisions(self, **params: object) -> tuple[list[int], str | None]:
        body = self.client.get("/api/v1/events", params=params).json()
        return [e["revision"] for e in body["events"]], body["next_cursor"]


@pytest.fixture
def database(tmp_path: Path) -> Path:
    return tmp_path / "events.sqlite3"


def test_scenario_changes_are_recorded_once(database: Path) -> None:
    bench = Bench(database)
    for quarter in range(20):
        bench.rig.clock.monotonic_now = quarter * 0.25
        bench.simulation.tick()
    bench.writer.write_pending()
    events = bench.client.get("/api/v1/events", params={"limit": 100}).json()
    reasons = [e["reason"] for e in reversed(events["events"])]
    assert reasons.count("safety_state_changed") == 2
    assert reasons.count("replies_started") == 1
    assert reasons.count("replies_withheld") == 1
    latest_state = next(
        e for e in events["events"] if e["reason"] == "safety_state_changed"
    )
    assert "permission_stale" in latest_state["details"]["charge_reasons"]
    assert latest_state["run_id"] == "run" and latest_state["revision"] > 0


def test_at_diag_002_01_pages_and_retention_are_bounded(database: Path) -> None:
    bench = Bench(database, max_rows=10)
    bench.seed(25)
    first, cursor = bench.revisions(limit=4)
    assert first == [24, 23, 22, 21] and cursor
    second, _ = bench.revisions(limit=4, cursor=cursor)
    assert second == [20, 19, 18, 17]
    everything, end = bench.revisions(limit=100)
    assert everything == list(range(24, 14, -1)) and end is None

    bench.seed(20)  # the old position has now been pruned
    expired = bench.client.get("/api/v1/events", params={"cursor": cursor})
    assert (expired.status_code, expired.json()["code"]) == (410, "cursor_expired")


def test_retention_by_age_and_duplicate_ids(database: Path) -> None:
    bench = Bench(database)
    event = Event(
        event_id="same",
        at=bench.rig.clock.utc(),
        run_id="run",
        revision=1,
        device_id=None,
        mode="simulation",
        severity="info",
        reason="once",
    )
    bench.store.add([event])
    bench.store.add([event])
    assert len(bench.store.page(None, 10)[0]) == 1
    bench.rig.clock.utc_now += timedelta(seconds=3601)
    bench.store.add([])
    assert bench.store.page(None, 10)[0] == []


def test_at_diag_002_01_export_authorization_and_limits(database: Path) -> None:
    bench = Bench(database, max_export_rows=5)
    bench.seed(3)
    assert bench.export(None).status_code == 401
    assert bench.export("wrong").status_code == 403
    assert bench.export(seconds=7200).json()["code"] == "range_too_long"
    bench.writer.write_pending()  # the denials above are now history too
    assert bench.export().json()["code"] == "too_many_rows"

    roomy = Bench(database.with_name("roomy.sqlite3"))
    roomy.seed(2)
    allowed = roomy.export()
    assert allowed.status_code == 200
    assert allowed.json()["count"] == len(allowed.json()["events"]) > 0
    assert "attachment" in allowed.headers["content-disposition"]
    roomy.writer.write_pending()
    newest = roomy.store.page(None, 1)[0][0]
    assert (newest.reason, newest.details["outcome"]) == ("export_attempt", "allowed")


def test_export_is_disabled_without_a_credential_and_rate_limited(
    database: Path,
) -> None:
    bench = Bench(database, credential=None, per_minute=2)
    assert bench.export("").status_code == 403
    assert bench.export().status_code == 403
    assert bench.export().status_code == 429
    bench.rig.clock.monotonic_now = 60
    assert bench.export().status_code == 403


def test_at_sec_001_01_secrets_and_markers_stay_out(
    database: Path, caplog: pytest.LogCaptureFixture
) -> None:
    bench = Bench(database)
    bench.recorder.record(
        "seeded", device_id=MARKER, outcome=MARKER, payload=SECRET, reason_text=MARKER
    )
    bench.writer.write_pending()
    bench.export("wrong")
    bench.writer.write_pending()
    exported = bench.export().text
    listed = bench.client.get("/api/v1/events").text
    bad = bench.client.get("/api/v1/events", params={"limit": MARKER})
    assert bad.status_code == 422
    stored = b"".join(p.read_bytes() for p in database.parent.glob("events.sqlite3*"))
    for text in (exported, listed, bad.text, caplog.text, stored.decode("latin-1")):
        assert "RESTRICTED" not in text and SECRET not in text
    assert "[redacted]" in exported


def test_at_rel_storage_failure_is_visible_and_does_not_block(tmp_path: Path) -> None:
    blocker = tmp_path / "not-a-directory"
    blocker.write_text("x", encoding="utf-8")
    bench = Bench(blocker / "events.sqlite3", queue=2)
    for quarter in range(20):
        bench.rig.clock.monotonic_now = quarter * 0.25
        bench.simulation.tick()  # output still stops on expiry with no storage
    assert bench.publisher.latest() is not None
    assert bench.writer.dropped > 0
    bench.writer.write_pending()
    health = bench.client.get("/health").json()["event_history"]
    assert health["degraded"] and health["write_errors"] == 1
    assert bench.client.get("/api/v1/events").status_code == 503
    assert bench.export().status_code == 503


def test_at_diag_001_02_event_routes_are_read_only(database: Path) -> None:
    bench = Bench(database)
    for path in ("/api/v1/events", "/api/v1/events/export"):
        for method in ("post", "put", "patch", "delete"):
            assert bench.client.request(method, path).status_code == 405
