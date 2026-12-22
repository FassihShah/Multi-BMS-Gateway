import shutil
from hashlib import sha256
from pathlib import Path
from typing import Any

import pytest
import yaml

from multi_bms_gateway import main as cli
from multi_bms_gateway.simulator.replay import ReplayRejected, replay

FIXTURE = Path("fixtures/replay/artificial-a")


@pytest.fixture
def copy(tmp_path: Path) -> Path:
    shutil.copytree(FIXTURE, tmp_path, dirs_exist_ok=True)
    return tmp_path / "manifest.yaml"


def change(manifest: Path, **values: object) -> None:
    content: dict[str, Any] = yaml.safe_load(manifest.read_text("utf-8"))
    content.update(values)
    content = {k: v for k, v in content.items() if v is not None}
    manifest.write_text(yaml.safe_dump(content), encoding="utf-8")


def rewrite_trace(manifest: Path, text: str) -> None:
    (manifest.parent / "trace.jsonl").write_bytes(text.encode())
    change(manifest, trace_sha256=sha256(text.encode()).hexdigest())


def test_at_sim_002_01_repeated_runs_agree() -> None:
    first, second = (replay(FIXTURE / "manifest.yaml") for _ in range(2))
    assert first[1:] == second[1:]
    assert first[0]["run_id"] != second[0]["run_id"]
    assert (first[0]["mode"], first[0]["origin"]) == ("replay", "artificial")

    decisions = [r for r in first if r["event"] == "decision"]
    assert [d["t"] for d in decisions] == [0.0, 1.0, 2.0, 3.0, 5.0]
    assert [d["submitted"] for d in decisions] == [True, True, True, True, False]
    assert {d["decision"]["source_mode"] for d in decisions} == {"replay"}
    assert decisions[-1]["decision"]["state"] == "degraded"
    assert len(first[-1]["peer_received"]) == 4


def test_line_endings_do_not_change_the_fixture(copy: Path) -> None:
    trace = copy.parent / "trace.jsonl"
    trace.write_bytes(trace.read_bytes().replace(b"\r\n", b"\n"))
    trace.write_bytes(trace.read_bytes().replace(b"\n", b"\r\n"))
    assert len(replay(copy)) == 7


@pytest.mark.parametrize(
    "values",
    [
        {"devices": None},
        {"source_device_id": "sim-B"},
        {
            "devices": [
                {"device_id": "sim-A", "interface": "sim-a", "profile": "unknown"}
            ]
        },
        {"rights": None},
        {"origin": "live"},
        {"trace_sha256": "0" * 64},
        {"trace": "../trace.jsonl"},
        {"start_utc": "2026-01-01T00:00:00"},
        {"end_s": 1.0},
    ],
)
def test_at_sim_002_01_bad_association_emits_nothing(
    copy: Path, values: dict[str, object], capsys: pytest.CaptureFixture[str]
) -> None:
    change(copy, **values)
    with pytest.raises(SystemExit) as rejected:
        cli.main(["--replay", str(copy)])
    output = capsys.readouterr()
    assert rejected.value.code == 2 and output.out == ""
    assert "Replay rejected" in output.err


@pytest.mark.parametrize(
    "line",
    [
        '{"t": 0.0, "interface": "other", "frame_id": 1281, "data": "00"}',
        '{"t": 0.0, "interface": "sim-a", "frame_id": 1281, "data": "0"}',
        (
            '{"t": 0.0, "interface": "sim-a", "frame_id": 1281, "data": "00",'
            ' "source_mode": "simulation"}'
        ),
        "not json",
    ],
)
def test_bad_trace_lines_are_rejected(copy: Path, line: str) -> None:
    rewrite_trace(copy, line + "\n")
    with pytest.raises(ReplayRejected):
        replay(copy)


def test_time_going_backwards_is_rejected(copy: Path) -> None:
    lines = (FIXTURE / "trace.jsonl").read_text("utf-8").splitlines()
    rewrite_trace(copy, "\n".join(reversed(lines)) + "\n")
    with pytest.raises(ReplayRejected, match="backwards"):
        replay(copy)


def test_replay_cannot_be_served() -> None:
    with pytest.raises(SystemExit) as rejected:
        cli.main(["--replay", str(FIXTURE / "manifest.yaml"), "--serve"])
    assert rejected.value.code == 2
