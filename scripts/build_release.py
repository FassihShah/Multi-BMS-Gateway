"""Build the release folder for the committed revision, with digests.

Run from the checkout root inside the development environment:

    python scripts/build_release.py
"""

import hashlib
import json
import platform
import subprocess
import sys
from importlib import metadata
from pathlib import Path

from multi_bms_gateway.drivers import BATTERY_DRIVERS
from multi_bms_gateway.settings import SimulationSettings

ROOT = Path(__file__).resolve().parents[1]
LOCK = "requirements-dev.lock"
INVERTER_PROFILES = ["synthetic-inverter-v1", "synthetic-aggregate-v1"]


def git(*args: str) -> str:
    done = subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    )
    return done.stdout.strip()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def licenses(lock: str) -> dict[str, dict[str, str]]:
    """What each locked package declares about itself. Not a legal review."""
    found = {}
    for line in lock.splitlines():
        if "==" not in line:
            continue
        name, version = line.strip().split("==")
        info = metadata.metadata(name)
        declared = info.get("License-Expression") or ", ".join(
            entry.split("::")[-1].strip()
            for entry in info.get_all("Classifier") or []
            if entry.startswith("License")
        )
        found[name] = {"version": version, "license": declared or "not declared"}
    return found


def main() -> int:
    # The package holds the committed files, so uncommitted edits would be lost.
    if git("status", "--porcelain"):
        print("Commit or remove local changes first.", file=sys.stderr)
        return 1
    revision = git("rev-parse", "HEAD")
    out = ROOT / "dist" / f"release-{revision[:12]}"
    if out.exists():
        print(f"{out} already exists; remove it to rebuild.", file=sys.stderr)
        return 1
    out.mkdir(parents=True)

    git("archive", "--format=zip", "-o", str(out / "source.zip"), "HEAD")
    subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--quiet", "--no-deps"]
        + ["--no-build-isolation", "--wheel-dir", str(out), str(ROOT)],
        check=True,
    )
    schema = SimulationSettings.model_json_schema()
    (out / "config-schema.json").write_text(
        json.dumps(schema, indent=2), encoding="utf-8"
    )

    manifest = {
        "revision": revision,
        "scope": "simulation and replay only; no physical transmission",
        "built_with": {
            "python": platform.python_version(),
            "system": platform.system(),
            "machine": platform.machine(),
        },
        "profiles": {
            "battery": sorted(BATTERY_DRIVERS),
            "inverter": INVERTER_PROFILES,
            "manufacturer": [],
        },
        "artifacts_sha256": {path.name: digest(path) for path in sorted(out.iterdir())},
        "dependencies": licenses((ROOT / LOCK).read_text(encoding="utf-8")),
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
