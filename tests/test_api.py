from collections.abc import Iterator
from threading import Event
from typing import Any
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from helpers import Rig

from multi_bms_gateway.api.app import create_app
from multi_bms_gateway.core.virtual_bms import VirtualBms
from multi_bms_gateway.diagnostics.snapshots import Publisher
from multi_bms_gateway.drivers.inverter_synthetic import SyntheticInverterProfile
from multi_bms_gateway.interfaces.inverter_sink import InProcessSink
from multi_bms_gateway.simulator.live import LiveSimulation

A = ("sim-A", "sim-a", "synthetic-a-v1")
B = ("sim-B", "sim-b", "synthetic-b-v1")


class Demo:
    def __init__(self) -> None:
        self.rig = Rig(A, B)
        self.sink = InProcessSink()
        profile = SyntheticInverterProfile()
        self.publisher = Publisher(self.rig.clock)
        self.simulation = LiveSimulation(
            [(A[1], A[2]), (B[1], B[2])],
            self.rig.clock,
            self.rig.transport,
            self.rig.registry,
            VirtualBms(self.rig.registry, "sim-A", profile, self.sink),
            profile,
            self.sink,
            self.publisher,
            permissions_for_s=1.0,
        )
        self.client = TestClient(
            create_app(self.publisher), base_url="http://127.0.0.1"
        )

    def get(self, path: str) -> Any:
        response = self.client.get(path)
        assert response.status_code == 200, response.text
        assert response.headers["cache-control"] == "no-store"
        return response.json()

    def run_until(self, second: float) -> None:
        while self.rig.clock.monotonic_now < second:
            self.rig.clock.monotonic_now += 0.25
            self.simulation.tick()


@pytest.fixture
def demo() -> Iterator[Demo]:
    demo = Demo()
    demo.simulation.tick()
    yield demo


def test_at_ops_001_01_stale_permission_is_visible_and_stops_output(
    demo: Demo,
) -> None:
    healthy = demo.get("/api/v1/inverter")
    assert healthy["decision"]["state"] == "ready"
    assert healthy["last_submission"]["submitted"] is True
    assert healthy["replied_this_cycle"] is True
    assert healthy["last_reply_received_by_peer"]["charge_limit_a"] == 12.0

    demo.run_until(4.0)

    devices = demo.get("/api/v1/batteries")["devices"]
    assert [d["device_id"] for d in devices] == ["sim-A", "sim-B"]
    for device in devices:
        assert device["source_mode"] == "simulation"
        assert device["fields"]["voltage_v"]["quality"] == "valid"
        assert device["fields"]["charge_allowed"]["quality"] == "stale"
    stale = demo.get("/api/v1/inverter")
    assert "permission_stale" in stale["decision"]["charge"]["reasons"]
    assert stale["replied_this_cycle"] is False
    sent = len(demo.sink.received)
    demo.run_until(6.0)
    assert len(demo.sink.received) == sent == stale["replies_sent"]
    assert demo.get("/api/v1/gateway")["safety_state"] == "degraded"


def test_at_diag_001_01_values_keep_units_quality_and_provenance(demo: Demo) -> None:
    body = demo.get("/api/v1/batteries/sim-A")
    assert body["run_id"] == "run" and body["current"] is True
    fields = body["device"]["fields"]
    assert fields["voltage_v"]["unit"] == "V"
    assert fields["charge_allowed"]["value"] is True
    assert fields["current_a"] == {
        "value": None,
        "unit": "A",
        "quality": "unsupported",
        "updated_at": None,
        "age_s": None,
    }


def test_stalled_worker_is_not_reported_as_current(demo: Demo) -> None:
    demo.rig.clock.monotonic_now = 5.0  # no tick, so nothing was republished
    assert demo.get("/api/v1/gateway")["current"] is False
    assert demo.client.get("/health").status_code == 503


def test_failed_worker_is_visible(demo: Demo) -> None:
    demo.rig.registry.ingest = Mock(side_effect=RuntimeError)  # type: ignore[method-assign]
    demo.simulation.run(Event())  # returns after the failure
    assert demo.client.get("/health").json()["worker"] == "failed"
    assert demo.get("/api/v1/inverter")["current"] is False


def test_errors_and_host_check(demo: Demo) -> None:
    missing = demo.client.get("/api/v1/batteries/sim-Z")
    assert missing.status_code == 404
    assert missing.json()["code"] == "unknown_device"
    assert missing.json()["request_id"]
    foreign = demo.client.get("/health", headers={"host": "example.test"})
    assert foreign.status_code == 400
    origin = demo.client.get("/health", headers={"origin": "http://example.test"})
    assert "access-control-allow-origin" not in origin.headers
    assert demo.client.get("/docs").status_code == 404


def test_aggregate_route_names_the_single_source(demo: Demo) -> None:
    body = demo.get("/api/v1/aggregate")
    assert (body["kind"], body["source_device_id"]) == ("single_device", "sim-A")


def test_no_snapshot_yet() -> None:
    client = TestClient(create_app(Demo().publisher), base_url="http://127.0.0.1")
    assert client.get("/api/v1/batteries").status_code == 503


def test_api_has_no_write_route(demo: Demo) -> None:
    schema = demo.get("/openapi.json")
    assert {method for path in schema["paths"].values() for method in path} == {"get"}
    for method in ("post", "put", "patch", "delete"):
        assert demo.client.request(method, "/api/v1/gateway").status_code == 405
