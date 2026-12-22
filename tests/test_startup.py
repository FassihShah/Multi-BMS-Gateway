import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from multi_bms_gateway import main as cli
from multi_bms_gateway.simulation import SimulationTransport


def test_startup(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["--config", "config/simulation.yaml"]) == 0
    event = json.loads(capsys.readouterr().out)
    assert event["event"] == "simulation_started"
    assert event["destination"] == "in-process"
    assert event["mode"] == "simulation"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("destination", "can0"),
        ("mode", "supervised_live"),
        ("mode", "replay"),
        ("source", "socketcan"),
        ("profile", "pylontech"),
        ("interface", "can1"),
    ],
)
def test_at_sim_001_02_reject_before_transport_creation(
    field: str, value: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = {
        "mode": "simulation",
        "source": "synthetic",
        "profile": "synthetic-demo",
        "destination": "in-process",
    }
    config[field] = value
    path = tmp_path / "invalid.yaml"
    path.write_text(json.dumps(config), encoding="utf-8")
    factory = Mock()
    monkeypatch.setattr(cli, "SimulationTransport", factory)
    with pytest.raises(SystemExit) as rejected:
        cli.main(["--config", str(path)])
    assert rejected.value.code == 2
    factory.assert_not_called()


def test_injected_clock() -> None:
    transport = SimulationTransport(clock=lambda: 12.5)
    transport.start()
    assert transport.receive().received_at_monotonic == 12.5
