import json
from pathlib import Path
from unittest.mock import Mock

import pytest
import yaml

from multi_bms_gateway import main as cli


def test_startup(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["--config", "config/simulation.yaml"]) == 0
    event, snapshot, exchange = map(json.loads, capsys.readouterr().out.splitlines())
    assert event["event"] == "simulation_started"
    assert event["destination"] == "in-process"
    assert event["mode"] == "simulation"
    assert snapshot["run_id"] == event["run_id"]
    assert snapshot["rejections"] == []
    assert len(snapshot["devices"]) >= 1
    for device in snapshot["devices"]:
        fields = dict(device["fields"])
        assert device["source_mode"] == "simulation"
        assert fields["voltage_v"]["quality"] == "valid"
        assert fields["charge_allowed"]["quality"] == "stale"
    assert [e["submitted"] for e in exchange["exchanges"]] == [True, True, False, False]
    assert len(exchange["peer_received"]) == 2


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
    config = yaml.safe_load(Path("config/simulation.yaml").read_text("utf-8"))
    config[field] = value
    path = tmp_path / "invalid.yaml"
    path.write_text(json.dumps(config), encoding="utf-8")
    factory = Mock()
    monkeypatch.setattr(cli, "SimulationTransport", factory)
    with pytest.raises(SystemExit) as rejected:
        cli.main(["--config", str(path)])
    assert rejected.value.code == 2
    factory.assert_not_called()


@pytest.mark.parametrize(
    "change",
    [{"profile": "pylontech"}, {"interface": "can0"}, {"device_id": ""}],
)
def test_reject_unregistered_or_physical_device(
    change: dict[str, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = yaml.safe_load(Path("config/simulation.yaml").read_text("utf-8"))
    config["devices"][0].update(change)
    path = tmp_path / "invalid.yaml"
    path.write_text(json.dumps(config), encoding="utf-8")
    factory = Mock()
    monkeypatch.setattr(cli, "SimulationTransport", factory)
    with pytest.raises(SystemExit) as rejected:
        cli.main(["--config", str(path)])
    assert rejected.value.code == 2
    factory.assert_not_called()


def test_reject_unconfigured_virtual_bms_source(tmp_path: Path) -> None:
    config = yaml.safe_load(Path("config/simulation.yaml").read_text("utf-8"))
    config["virtual_bms"]["source_device_id"] = "sim-Z"
    path = tmp_path / "invalid.yaml"
    path.write_text(json.dumps(config), encoding="utf-8")
    with pytest.raises(SystemExit) as rejected:
        cli.main(["--config", str(path)])
    assert rejected.value.code == 2
