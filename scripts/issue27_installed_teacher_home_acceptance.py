"""#27: actual installed Suite wheel + official owners, fictional teacher journey.

Explicit integration/release qualification only. Downloads SHA-pinned official
owners only with --download-official, and PyPI binary dependencies only with
--allow-index-dependencies. Creates an isolated test venv and fictional Core
workspace in OS temp. Does NOT qualify real workspace write confinement.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
import shutil
import tempfile
import urllib.request
import venv
from pathlib import Path
from typing import Final

from scripts.issue16_official_wheel_acceptance import (
    OfficialWheel,
    inspect_official_wheel,
)
from scripts.issue21_disposable_selected_profiles import _disposable_environment
from scripts.issue21_native_attention_acceptance import (
    _SETUP,
    _SETUP_MARKER,
    _run,
    _snapshot,
)
from scripts.issue21_scoreform_offline_preflight import (
    _RELEASE_BY_COMPONENT,
    _safe_wheelhouse,
)

_OWNERS: Final = ("core", "scoreform", "quillan", "concord")
_MARKER: Final = "_PDS27_INSTALLED_JOURNEY="
_MAX_WHEEL_BYTES: Final = 48 * 1024 * 1024

# Deliberately executed by the INSTALLED interpreter with -I, from a separate
# empty cwd. No scripts, repo paths, or source checkout are inserted into sys.path.
_CHILD: Final = r'''
import importlib
import json
import os
import sys
from importlib.metadata import entry_points, version
from io import StringIO
from pathlib import Path

expected = (
    ("paper-data-suite", "0.2.0", "paper_data_suite"),
    ("pds-core", "0.6.7", "pds_core"),
    ("scoreform", "0.13.0", "scoreform"),
    ("quillan", "0.10.6", "quillan"),
    ("pds-concord", "0.3.4", "concord"),
)
target = Path(sys.prefix).resolve(strict=True)
for distribution, required, package in expected:
    if version(distribution) != required:
        raise SystemExit("unexpected_installed_version")
    imported = importlib.import_module(package)
    location = Path(imported.__file__).resolve(strict=True)
    if not location.is_relative_to(target):
        raise SystemExit("source_shadowing_refused")
if not any(item.name == "pds" for item in entry_points(group="console_scripts")):
    raise SystemExit("installed_pds_entry_point_missing")
print("_PDS27_STAGE=imports_verified", flush=True)

from paper_data_suite.evergreen_local_application_inventory import (
    collect_local_launch_inventory,
)
from paper_data_suite.teacher_experience_contracts import (
    CoreTeacherContractObservation,
)
from paper_data_suite.teacher_home import run_teacher_home

def refuse_action(*args, **kwargs):
    raise AssertionError("unrelated_action_invoked")

def run_home(choices):
    out = StringIO()
    result = run_teacher_home(
        input_stream=StringIO(choices), output=out,
        collect_inventory=collect_local_launch_inventory,
        launch=refuse_action, doctor=refuse_action, show_help=refuse_action,
        recent=lambda: (),
        observe_contract=lambda: CoreTeacherContractObservation(
            False, frozenset(), False, False,
        ),
    )
    if result != 0:
        raise SystemExit("teacher_home_nonzero")
    text = out.getvalue()
    root = os.environ["PDS_WORKSPACE_ROOT"]
    if root in text or "PDS21_SYNTHETIC_ONLY" in text:
        raise SystemExit("private_source_disclosure")
    return text

# First prove a selected class/modules can be cancelled without invoking
# attention. Then take a fresh, explicitly confirmed manual journey.
cancelled = run_home("10\n1\n4\n\nq\n")
if "Cancelled. No attention evaluation started." not in cancelled:
    raise SystemExit("cancel_not_honored")
if "ATTENTION — read-only module reports" in cancelled:
    raise SystemExit("cancel_invoked_evaluation")
print("_PDS27_STAGE=cancel_verified", flush=True)

text = run_home("10\n1\n4\ne\nq\n")
print("_PDS27_STAGE=confirmed_returned", flush=True)
expected = (
    ("confirm", "Attention Needed — Confirm"),
    ("report", "ATTENTION — read-only module reports; no actions executed"),
    ("coverage", "Coverage: 3/6 modules evaluated (partial)"),
    ("scoreform", "ScoreForm: Evaluated:"),
    ("quillan", "Quillan: Evaluated:"),
    ("concord", "Concord: Evaluated:"),
    ("meridian", "Meridian: Provider not declared"),
)
for name, fragment in expected:
    if fragment not in text:
        print("_PDS27_STAGE=missing_" + name, flush=True)
        raise SystemExit("unexpected_teacher_home_display")

# The screen remains a selected, teacher-confirmed status view, not an all-clear
# for the three modules without installed providers.
if "Coverage: 6/6" in text or "PRIVATE_" in text:
    raise SystemExit("misleading_or_private_display")
print("_PDS27_STAGE=confirmed_verified", flush=True)
print("_PDS27_INSTALLED_JOURNEY=" + json.dumps(
    {"installed": True, "cancelled": True, "evaluated": 3,
     "coverage": "partial", "private_text": False,
     "actions_executed": False},
    sort_keys=True, separators=(",", ":"),
))
'''


def _last_safe_stage(raw: str) -> str:
    """Only fixed public stages; never forward raw child stderr or report."""
    expected = {
        "imports_verified", "cancel_verified", "confirmed_returned",
        "confirmed_verified", "missing_confirm", "missing_report",
        "missing_coverage", "missing_scoreform", "missing_quillan",
        "missing_concord", "missing_meridian",
    }
    codes = [
        line.partition("=")[2]
        for line in raw.splitlines()
        if line.startswith("_PDS27_STAGE=")
    ]
    if not codes or any(code not in expected for code in codes):
        return "unknown"
    return codes[-1]


def _validate_receipt(raw: str) -> bool:
    markers = [
        line.partition("=")[2]
        for line in raw.splitlines()
        if line.startswith(_MARKER)
    ]
    if len(markers) != 1 or len(markers[0]) > 512:
        return False
    try:
        value: object = json.loads(markers[0])
    except (ValueError, TypeError):
        return False
    return value == {
        "installed": True,
        "cancelled": True,
        "evaluated": 3,
        "coverage": "partial",
        "private_text": False,
        "actions_executed": False,
    }


def _download_official(wheels: Path, spec: OfficialWheel) -> str:
    """Fixed refusal code; transient connection failures may retry once."""
    contents: bytes | None = None
    for attempt in range(2):
        try:
            # Unique query avoids stale GitHub release CDN JWT redirects.
            # Publisher bytes are still required to match the pinned digest.
            fresh_url = spec.url + "?pds_ci=" + secrets.token_hex(12)
            with urllib.request.urlopen(fresh_url, timeout=45) as response:
                contents = response.read(_MAX_WHEEL_BYTES + 1)
            break
        except (OSError, ValueError):
            if attempt == 1:
                return "network_unavailable"
    if contents is None or not 0 < len(contents) <= _MAX_WHEEL_BYTES:
        return "size_refused"
    if hashlib.sha256(contents).hexdigest() != spec.digest:
        return "digest_refused"
    try:
        (wheels / spec.filename).write_bytes(contents)
    except (OSError, ValueError):
        return "write_refused"
    return inspect_official_wheel(wheels, spec).status


def _run_teacher_journey(
    python: Path, case: Path, scope_env: dict[str, str],
) -> str:
    setup = _run(
        python, ["-B", "-c", _SETUP],
        case, scope_env, timeout=60,
    )
    if (
        setup is None or setup.returncode != 0
        or setup.stdout.strip() != _SETUP_MARKER
    ):
        return "fixture_unavailable"
    root = case / "workspace"
    before = _snapshot(root)
    journey = _run(
        python, ["-B", "-c", _CHILD],
        case, scope_env, timeout=180,
    )
    if _snapshot(root) != before:
        return "workspace_modified"
    if journey is None:
        return "installed_teacher_journey_failed_no_process"
    if journey.returncode != 0 or not _validate_receipt(journey.stdout):
        return "installed_teacher_journey_failed_" + _last_safe_stage(
            journey.stdout
        )
    return "installed_teacher_journey_passed"


def run_managed_bootstrap_acceptance(environment: Path) -> str:
    """Exercise an explicitly supplied bootstrap target using fictional records."""
    try:
        root = environment.resolve(strict=True)
        python = root / (
            "Scripts/python.exe" if os.name == "nt" else "bin/python"
        )
        if (
            not python.is_file()
            or not (root / "pyvenv.cfg").is_file()
            or not (root / ".pds-suite-environment.json").is_file()
        ):
            return "managed_environment_invalid"
        store = root / ".pds-attention-artifacts"
        if not _safe_wheelhouse(store):
            return "managed_artifacts_unavailable"
        for owner in _OWNERS:
            spec = _RELEASE_BY_COMPONENT[owner]
            if inspect_official_wheel(store, spec).status != "verified_metadata":
                return "managed_artifacts_unverified"
        with tempfile.TemporaryDirectory(prefix="pds27_managed_") as tmp:
            scratch = Path(tmp).resolve(strict=True)
            home, case = scratch / "home", scratch / "case"
            home.mkdir()
            case.mkdir()
            env = _disposable_environment(home)
            env["PDS_WORKSPACE_ROOT"] = str(case / "workspace")
            # Deliberately no PDS_ATTENTION_WHEELHOUSE. The installed Suite
            # must discover its own retained release artifacts.
            return _run_teacher_journey(python, case, env)
    except (OSError, ValueError, RuntimeError, KeyError):
        return "managed_qualification_unavailable"


def run_installed_acceptance(
    suite_wheel: Path, *,
    wheelhouse: Path | None,
    allow_download: bool,
) -> str:
    """Return a fixed status code. Never display subprocess source output."""
    if (
        not suite_wheel.is_file() or suite_wheel.is_symlink()
        or not suite_wheel.name.startswith("paper_data_suite-")
        or suite_wheel.suffix != ".whl"
    ):
        return "suite_wheel_invalid"
    if wheelhouse is not None and (
        not _safe_wheelhouse(wheelhouse) or allow_download
    ):
        return "wheelhouse_invalid"
    if wheelhouse is None and not allow_download:
        return "wheelhouse_required"

    try:
        with tempfile.TemporaryDirectory(prefix="pds27_installed_") as tmp:
            # Windows can expose TEMP via an 8.3 alias (RUNNER~1) while Core
            # and publisher custody require identity with the canonical path.
            scratch = Path(tmp).resolve(strict=True)
            home, wheels, case, venv_path = (
                scratch / "home", scratch / "wheels",
                scratch / "case", scratch / "venv",
            )
            for directory in (home, wheels, case):
                directory.mkdir()
            suite_copy = wheels / suite_wheel.name
            shutil.copyfile(suite_wheel, suite_copy)
            if hashlib.sha256(suite_copy.read_bytes()).digest() != (
                hashlib.sha256(suite_wheel.read_bytes()).digest()
            ):
                return "suite_wheel_copy_failed"

            for owner in _OWNERS:
                spec = _RELEASE_BY_COMPONENT[owner]
                if allow_download:
                    evidence = _download_official(wheels, spec)
                    if evidence != "verified_metadata":
                        # Owner and code are source-defined fixed strings, not
                        # network or provider-controlled exception messages.
                        return "official_wheel_" + owner + "_" + evidence
                else:
                    assert wheelhouse is not None
                    source = wheelhouse / spec.filename
                    if inspect_official_wheel(wheelhouse, spec).status != (
                        "verified_metadata"
                    ):
                        return "official_wheel_unverified"
                    shutil.copyfile(source, wheels / spec.filename)
                    if inspect_official_wheel(wheels, spec).status != (
                        "verified_metadata"
                    ):
                        return "official_wheel_unverified"

            venv.EnvBuilder(with_pip=True).create(venv_path)
            python = venv_path / (
                "Scripts/python.exe" if os.name == "nt" else "bin/python"
            )
            env = _disposable_environment(home)
            env.pop("PIP_NO_INDEX", None)
            specs = (_RELEASE_BY_COMPONENT[owner] for owner in _OWNERS)
            wheel_paths = [str(suite_copy)] + [
                str(wheels / spec.filename) for spec in specs
            ]
            install = _run(
                python,
                ["-m", "pip", "install", "--isolated", "--no-cache-dir",
                 "--only-binary=:all:", *wheel_paths],
                scratch, env, timeout=420,
            )
            if install is None or install.returncode != 0:
                return "installed_dependency_failed"
            checked = _run(
                python, ["-m", "pip", "check"], scratch, env, timeout=60
            )
            if checked is None or checked.returncode != 0:
                return "installed_dependency_check_failed"

            scope_env = dict(env)
            scope_env["PDS_WORKSPACE_ROOT"] = str(case / "workspace")
            scope_env["PDS_ATTENTION_WHEELHOUSE"] = str(wheels)
            return _run_teacher_journey(python, case, scope_env)
    except (OSError, ValueError, RuntimeError, KeyError):
        return "installed_qualification_unavailable"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--suite-wheel", type=Path)
    mode.add_argument("--managed-environment", type=Path)
    parser.add_argument("--wheelhouse", type=Path)
    parser.add_argument("--download-official", action="store_true")
    parser.add_argument("--allow-index-dependencies", action="store_true")
    arguments = parser.parse_args(argv)
    if arguments.managed_environment is not None:
        if (
            arguments.wheelhouse is not None or arguments.download_official
            or arguments.allow_index_dependencies
        ):
            parser.error("managed acceptance does not accept download options")
        result = run_managed_bootstrap_acceptance(arguments.managed_environment)
    else:
        if not arguments.allow_index_dependencies:
            parser.error(
                "disposable installation requires --allow-index-dependencies"
            )
        result = run_installed_acceptance(
            arguments.suite_wheel,
            wheelhouse=arguments.wheelhouse,
            allow_download=arguments.download_official,
        )
    print("PDS27_INSTALLED_ACCEPTANCE " + result)
    return 0 if result == "installed_teacher_journey_passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
