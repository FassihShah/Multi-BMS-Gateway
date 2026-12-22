import json
from pathlib import Path
from unittest.mock import Mock

import pytest
import yaml
from helpers import WINDOWS, Rig, a_measurement, a_permission

from multi_bms_gateway import main as cli
from multi_bms_gateway.core.aggregation import Aggregate, aggregate
from multi_bms_gateway.core.models import Quality, RegistrySnapshot
from multi_bms_gateway.core.virtual_bms import AggregateBms
from multi_bms_gateway.drivers.inverter_synthetic_aggregate import (
    AggregateReply,
    SyntheticAggregateProfile,
)
from multi_bms_gateway.interfaces.inverter_sink import InProcessSink

A = ("sim-A", "sim-a", "synthetic-a-v1")
B = ("sim-B", "sim-b", "synthetic-b-v1")
MEMBERS = ("sim-A", "sim-B")
CAPACITIES = {"sim-A": 1.0, "sim-B": 3.0}
CONFIG = Path("config/simulation-aggregate.yaml")


def b_measurement(soc: int = 80) -> bytes:
    return bytes((soc, 0x14, 0x00))


def b_permission(
    charge: int = 8, discharge: int = 8, fault: int = 0, charge_ok: int = 1
) -> bytes:
    return bytes((discharge, charge, fault, 1, charge_ok))


class Bench:
    def __init__(self) -> None:
        self.rig = Rig(A, B)
        self.sink = InProcessSink()
        self.profile = SyntheticAggregateProfile()
        self.bms = AggregateBms(
            self.rig.registry, MEMBERS, CAPACITIES, WINDOWS, self.profile, self.sink
        )
        self.rig.send("sim-a", 0x501, a_measurement(512, 200))
        self.rig.send("sim-a", 0x502, a_permission(0b11, 0))
        self.rig.send("sim-b", 0x611, b_measurement())
        self.rig.send("sim-b", 0x612, b_permission())

    def compose(
        self,
        snapshot: RegistrySnapshot | None = None,
        capacities: dict[str, float] = CAPACITIES,
    ) -> Aggregate:
        return aggregate(
            snapshot or self.rig.registry.snapshot(), MEMBERS, capacities, WINDOWS
        )

    def replies(self) -> list[AggregateReply]:
        return [self.profile.decode(payload) for _, payload in self.sink.received]


def with_field(
    snapshot: RegistrySnapshot, device_id: str, name: str, **change: object
) -> RegistrySnapshot:
    """Alter one field, which no synthetic frame can do on its own."""
    device = snapshot.device(device_id)
    fields = tuple(
        (n, state.model_copy(update=change) if n == name else state)
        for n, state in device.fields
    )
    devices = tuple(
        d.model_copy(update={"fields": fields}) if d.device_id == device_id else d
        for d in snapshot.devices
    )
    return snapshot.model_copy(update={"devices": devices})


def test_at_state_002_01_capacity_weighted_soc_or_unavailable() -> None:
    bench = Bench()
    assert bench.compose().soc_pct == 65.0
    missing = bench.compose(capacities={"sim-A": 1.0})
    assert missing.soc_pct is None
    assert missing.decision.charge.permitted  # capacity affects SoC only
    snapshot = bench.rig.registry.snapshot()
    assert [d.field("soc_pct").value for d in snapshot.devices] == [20.0, 80.0]


def test_at_state_002_03_minimum_limit_reaches_the_peer() -> None:
    bench = Bench()
    composed = bench.compose()
    assert (composed.decision.charge.limit_a, composed.charge_expires_in_s) == (8, 2)
    assert bench.bms.respond()[1]
    assert bench.replies() == [AggregateReply(True, True, 8.0, 8.0)]


def test_at_state_002_03_denial_and_expiry_withhold_their_direction() -> None:
    bench = Bench()
    bench.rig.send("sim-b", 0x612, b_permission(charge_ok=0))
    snapshot = with_field(
        bench.rig.registry.snapshot(),
        "sim-B",
        "discharge_allowed",
        quality=Quality.STALE,
    )
    decision = bench.compose(snapshot).decision
    assert not decision.charge.permitted and not decision.discharge.permitted
    assert decision.charge.reasons == ("sim-B:denied_by_battery",)
    assert decision.discharge.reasons == ("sim-B:permission_stale",)
    assert decision.charge.evidence_ok and not decision.discharge.evidence_ok

    charge_only = bench.compose(
        with_field(
            Bench().rig.registry.snapshot(),
            "sim-B",
            "discharge_allowed",
            quality=Quality.STALE,
        )
    ).decision
    assert charge_only.charge.permitted and not charge_only.discharge.permitted


@pytest.mark.parametrize("problem", ["unknown_fault", "native_fault", "disconnect"])
def test_at_state_002_03_one_member_blocks_both_directions(problem: str) -> None:
    bench = Bench()
    if problem == "unknown_fault":
        bench.rig.send("sim-b", 0x612, b_permission(fault=9))
    elif problem == "native_fault":
        bench.rig.send("sim-b", 0x612, b_permission(fault=2))
    else:  # sim-B stops reporting while sim-A continues
        bench.rig.clock.monotonic_now = 2.0
        bench.rig.send("sim-a", 0x501, a_measurement(512, 200))
        bench.rig.send("sim-a", 0x502, a_permission(0b11, 0))

    decision, submitted = bench.bms.respond()

    assert not submitted and bench.sink.received == []
    assert not decision.charge.permitted and not decision.discharge.permitted
    assert decision.members == MEMBERS
    assert len(bench.rig.registry.snapshot().devices) == 2


def test_zero_limit_never_becomes_an_allowance() -> None:
    bench = Bench()
    bench.rig.send("sim-b", 0x612, b_permission(charge=0))
    assert bench.compose().decision.charge.limit_a == 0.0


def test_member_update_after_encoding_discards_the_proposal() -> None:
    bench = Bench()
    _, proposal = bench.bms.propose()
    assert proposal is not None
    bench.rig.send("sim-b", 0x612, b_permission(charge=5))
    assert not bench.bms.gate.submit(proposal)
    assert bench.sink.received == []


def test_at_state_002_02_non_simulated_member_is_blocked() -> None:
    bench = Bench()
    snapshot = bench.rig.registry.snapshot()
    live = snapshot.device("sim-B").model_copy(update={"source_mode": "replay"})
    composed = bench.compose(
        snapshot.model_copy(update={"devices": (snapshot.device("sim-A"), live)})
    )
    assert composed.decision.state == "blocked" and not composed.decision.may_reply
    assert composed.soc_pct is None


@pytest.mark.parametrize(
    "change",
    [
        {"destination": "can1"},
        {"mode": "supervised_live"},
        {"virtual_bms": {"source_device_id": "sim-A", "profile": "x"}},
        {"aggregate": None},
    ],
)
def test_at_state_002_02_invalid_configuration_opens_nothing(
    change: dict[str, object], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = yaml.safe_load(CONFIG.read_text("utf-8")) | change
    path = tmp_path / "invalid.yaml"
    path.write_text(json.dumps(config), encoding="utf-8")
    factory = Mock()
    monkeypatch.setattr(cli, "SimulationTransport", factory)
    with pytest.raises(SystemExit) as rejected:
        cli.main(["--config", str(path)])
    assert rejected.value.code == 2
    factory.assert_not_called()


def test_entry_point_runs_the_aggregate_scenario(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert cli.main(["--config", str(CONFIG)]) == 0
    _, snapshot, exchange = map(json.loads, capsys.readouterr().out.splitlines())
    assert [e["submitted"] for e in exchange["exchanges"]] == [True, True, False, False]
    assert exchange["peer_received"][0]["charge_limit_a"] == 6.0
    assert exchange["aggregate"]["decision"]["members"] == ["sim-A", "sim-B"]
    assert len(snapshot["devices"]) == 2
