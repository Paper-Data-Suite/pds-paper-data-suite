"""Suite #21 E1: explicit disposable official-wheel scoped-profile smoke.

Does NOT import Suite/teacher workspace or invoke readiness/attention. Installed
profile factories run only with --run-selected-profiles and only from four
freshly SHA-verified official wheels in a scratch venv. A venv is NOT a sandbox.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import tempfile
import venv
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Literal

from scripts.issue16_official_wheel_acceptance import (
    OfficialWheel,
    WheelEvidence,
    inspect_official_wheel,
)
from scripts.issue21_scoreform_offline_preflight import (
    _RELEASE_BY_COMPONENT,
    _safe_wheelhouse,
)

_OWNERS: Final = ("scoreform", "quillan", "concord")
_COMPONENTS: Final = ("core", *_OWNERS)
_ALLOWED_DIAGNOSTICS: Final = frozenset(
    {
        "provider.valid", "provider.entry_point_missing",
        "provider.entry_point_ambiguous", "provider.metadata_invalid",
        "provider.distribution_mismatch", "provider.entry_point_name_invalid",
        "provider.load_failed", "provider.not_callable", "provider.call_failed",
        "provider.profile_invalid", "provider.identity_mismatch",
        "provider.core_incompatible", "provider.identity_conflict",
        "capability_absent", "installed_version_mismatch", "diagnosis_unavailable",
    }
)
_MARKER = "_PDS21_E1_RESULT="

E1Code = Literal[
    "wheelhouse_unavailable", "wheel_evidence_unverified",
    "disposable_install_failed", "disposable_probe_failed",
    "profile_result_invalid", "profile_not_qualified", "selected_profiles_valid",
]


@dataclass(frozen=True, slots=True)
class E1Observation:
    """Static result; fixed owner IDs and bounded diagnostic codes only."""

    code: E1Code
    profiles: tuple[str, ...] = ()

    @property
    def all_valid(self) -> bool:
        return self.code == "selected_profiles_valid"


# Executed with -I/-B in a new isolated venv, never inside teacher home.
# The child does NOT invoke attention/readiness, read teacher workspace data,
# or import the Suite repo. It emits bounded static Core status codes only.
_CHILD: Final = '''
import json
from importlib.metadata import version
from pds_core.module_operations import ModuleOperationsProfile
from pds_core.provider_diagnostics import diagnose_selected_core_provider
SPECS = (
    ("scoreform", "scoreform", "0.13.0"),
    ("quillan", "quillan", "0.10.6"),
    ("concord", "pds-concord", "0.3.4"),
)
ALLOWED = frozenset(%r)
rows = []
try:
    core_ok = version("pds-core") == "0.6.7"
except Exception:
    core_ok = False
for owner, distribution, installed_version in SPECS:
    status = "installed_version_mismatch"
    try:
        if core_ok and version(distribution) == installed_version:
            diagnostic = diagnose_selected_core_provider(
                provider_kind="module_operations",
                entry_point_name=owner,
                expected_distribution=distribution,
            )
            status = diagnostic.code
            if status == "provider.valid":
                profile = diagnostic.validated_profile
                if not isinstance(profile, ModuleOperationsProfile):
                    status = "diagnosis_unavailable"
                elif profile.module_id != owner:
                    status = "diagnosis_unavailable"
                elif profile.attention_provider is None:
                    status = "capability_absent"
    except Exception:
        status = "diagnosis_unavailable"
    rows.append([owner, status if status in ALLOWED else "diagnosis_unavailable"])
print("_PDS21_E1_RESULT=" + json.dumps(rows, separators=(",", ":")))
''' % (tuple(sorted(_ALLOWED_DIAGNOSTICS)),)


def _disposable_environment(home: Path) -> dict[str, str]:
    """Minimal OS bootstrap variables only; no tokens or PDS workspace hints."""
    keep = {"SYSTEMROOT", "WINDIR", "PATH", "PATHEXT", "COMSPEC", "LANG"}
    environment = {
        key: value for key, value in os.environ.items() if key.upper() in keep
    }
    environment.update(
        {
            "HOME": str(home), "USERPROFILE": str(home),
            "APPDATA": str(home), "LOCALAPPDATA": str(home),
            "TMP": str(home), "TEMP": str(home), "TMPDIR": str(home),
            "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1",
            "PIP_NO_INDEX": "1", "PIP_DISABLE_PIP_VERSION_CHECK": "1",
        }
    )
    return environment


def _run_disposable(
    wheelhouse: Path, specs: tuple[OfficialWheel, ...]
) -> E1Observation:
    """Fresh venv from locally verified wheels, never the current interpreter."""
    try:
        with tempfile.TemporaryDirectory(prefix="pds21_e1_profiles_") as temp:
            root = Path(temp)
            wheels = root / "wheels"
            wheels.mkdir()
            for spec in specs:
                original = wheelhouse / spec.filename
                destination = wheels / spec.filename
                shutil.copyfile(original, destination)
                # Verify copied bytes AGAIN before pip reads any archive.
                if inspect_official_wheel(wheels, spec).status != "verified_metadata":
                    return E1Observation("wheel_evidence_unverified")

            home = root / "home"
            home.mkdir()
            environment = root / "venv"
            venv.EnvBuilder(with_pip=True).create(environment)
            python = environment / (
                "Scripts/python.exe" if os.name == "nt" else "bin/python"
            )
            env = _disposable_environment(home)
            install = subprocess.run(
                [
                    str(python), "-I", "-m", "pip", "install", "--isolated",
                    "--no-index", "--no-deps", "--no-compile",
                    *(str(wheels / spec.filename) for spec in specs),
                ],
                cwd=root, env=env, capture_output=True, text=True,
                check=False, timeout=150,
            )
            if install.returncode != 0:
                return E1Observation("disposable_install_failed")
            executed = subprocess.run(
                [str(python), "-I", "-B", "-c", _CHILD],
                cwd=root, env=env, capture_output=True, text=True,
                check=False, timeout=90,
            )
            if executed.returncode != 0:
                return E1Observation("disposable_probe_failed")
            lines = [
                row.partition("=")[2]
                for row in executed.stdout.splitlines()
                if row.startswith(_MARKER)
            ]
            if len(lines) != 1 or len(lines[0]) > 4096:
                return E1Observation("profile_result_invalid")
            try:
                parsed = json.loads(lines[0])
                if (
                    type(parsed) is not list or len(parsed) != len(_OWNERS)
                    or any(
                        type(row) is not list or len(row) != 2
                        or type(row[0]) is not str or type(row[1]) is not str
                        for row in parsed
                    )
                    or tuple(row[0] for row in parsed) != _OWNERS
                    or any(row[1] not in _ALLOWED_DIAGNOSTICS for row in parsed)
                ):
                    return E1Observation("profile_result_invalid")
            except (TypeError, ValueError, KeyError):
                return E1Observation("profile_result_invalid")
            profiles = tuple(f"{row[0]}:{row[1]}" for row in parsed)
            if all(row[1] == "provider.valid" for row in parsed):
                return E1Observation("selected_profiles_valid", profiles)
            return E1Observation("profile_not_qualified", profiles)
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired):
        return E1Observation("disposable_probe_failed")


def inspect_disposable_selected_profiles(
    wheelhouse: Path,
    *,
    wheel_inspector: Callable[[Path, OfficialWheel], WheelEvidence] = (
        inspect_official_wheel
    ),
    smoke: Callable[[Path, tuple[OfficialWheel, ...]], E1Observation] = (
        _run_disposable
    ),
) -> E1Observation:
    """Verify 4 official pinned wheel archives BEFORE any optional code load."""
    if not _safe_wheelhouse(wheelhouse):
        return E1Observation("wheelhouse_unavailable")
    try:
        if not set(_COMPONENTS).issubset(_RELEASE_BY_COMPONENT):
            return E1Observation("wheel_evidence_unverified")
        specs = tuple(_RELEASE_BY_COMPONENT[owner] for owner in _COMPONENTS)
        for spec in specs:
            wheel_evidence = wheel_inspector(wheelhouse, spec)
            if (
                not isinstance(wheel_evidence, WheelEvidence)
                or wheel_evidence.status != "verified_metadata"
                or wheel_evidence.component != spec.component
                or wheel_evidence.version != spec.version
                or wheel_evidence.sha256 != spec.digest
            ):
                return E1Observation("wheel_evidence_unverified")
        smoke_result = smoke(wheelhouse, specs)
        if not isinstance(smoke_result, E1Observation):
            return E1Observation("profile_result_invalid")
        if smoke_result.code not in (
            "wheelhouse_unavailable", "wheel_evidence_unverified",
            "disposable_install_failed", "disposable_probe_failed",
            "profile_result_invalid", "profile_not_qualified",
            "selected_profiles_valid",
        ):
            return E1Observation("profile_result_invalid")
        if len(smoke_result.profiles) > len(_OWNERS):
            return E1Observation("profile_result_invalid")
        for i, row in enumerate(smoke_result.profiles):
            if (
                i >= len(_OWNERS)
                or not row.startswith(_OWNERS[i] + ":")
                or row.partition(":")[2] not in _ALLOWED_DIAGNOSTICS
            ):
                return E1Observation("profile_result_invalid")
        if smoke_result.code in {"selected_profiles_valid", "profile_not_qualified"}:
            if len(smoke_result.profiles) != len(_OWNERS):
                return E1Observation("profile_result_invalid")
            if smoke_result.code == "selected_profiles_valid" and any(
                row != f"{owner}:provider.valid"
                for row, owner in zip(smoke_result.profiles, _OWNERS)
            ):
                return E1Observation("profile_result_invalid")
        elif smoke_result.profiles:
            return E1Observation("profile_result_invalid")
        return smoke_result
    except Exception:
        return E1Observation("disposable_probe_failed")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheelhouse", type=Path, required=True)
    parser.add_argument(
        "--run-selected-profiles", action="store_true", required=True,
        help="explicitly load only the 3 named official profile factories",
    )
    args = parser.parse_args(argv)
    result = inspect_disposable_selected_profiles(args.wheelhouse)
    print(f"PDS21_E1_DISPOSABLE {result.code}")
    for row in result.profiles:
        print("PDS21_E1_SELECTED " + row)
    return 0 if result.all_valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
