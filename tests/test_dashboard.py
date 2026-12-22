import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from test_events import Bench

from multi_bms_gateway.api.dashboard import _STATIC


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    bench = Bench(tmp_path / "events.sqlite3")
    bench.simulation.tick()
    return bench.client


@pytest.mark.parametrize(
    ("path", "kind"),
    [
        ("/", "text/html"),
        ("/assets/app.js", "text/javascript"),
        ("/assets/styles.css", "text/css"),
    ],
)
def test_dashboard_files_are_served_locked_down(
    client: TestClient, path: str, kind: str
) -> None:
    response = client.get(path)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith(kind)
    assert "default-src 'self'" in response.headers["content-security-policy"]
    assert response.headers["cache-control"] == "no-store"


def test_at_diag_001_02_no_write_method_and_no_other_file(client: TestClient) -> None:
    for path in ("/", "/assets/app.js", "/api/v1/overview"):
        for method in ("post", "put", "patch", "delete"):
            assert client.request(method, path).status_code == 405
    for path in ("/assets/dashboard.py", "/assets/..%2Fapp.py"):
        assert client.get(path).status_code == 404


def test_page_works_offline_and_never_injects_markup() -> None:
    text = "".join(p.read_text("utf-8") for p in _STATIC.iterdir())
    assert not re.search(r"https?://", text)
    for unsafe in (
        "innerHTML",
        "insertAdjacentHTML",
        "eval(",
        "localStorage",
        "sessionStorage",
        "document.cookie",
    ):
        assert unsafe not in text


def test_overview_is_one_coherent_snapshot(client: TestClient) -> None:
    body = client.get("/api/v1/overview").json()
    assert body["decision"]["source_device_id"] == "sim-A"
    assert [d["device_id"] for d in body["devices"]] == ["sim-A"]
    assert body["decision"]["device_revision"] == body["devices"][0]["revision"]
    assert (body["mode"], body["destination"]) == ("simulation", "in-process")
    assert body["current"] and body["event_history"]["degraded"] is False
