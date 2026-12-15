"""Suite #21 E2B: explicit real native-attention smoke on synthetic workspace.

Four official wheels are hash-verified, copied, and reverified; transitive
binary dependencies are explicitly downloaded then installed offline in a
throwaway venv. Each genuine provider runs in its own subprocess against a
new synthetic Core workspace. No active teacher workspace is ever selected.

A virtual environment is NOT an OS sandbox. This is a trusted-host test,
not a guarantee that arbitrary code cannot write outside its workspace.
"""

from __future__ import annotations

import argparse
import hashlib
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
from scripts.issue21_disposable_selected_profiles import (
    _disposable_environment,
)
from scripts.issue21_scoreform_offline_preflight import (
    _RELEASE_BY_COMPONENT,
    _safe_wheelhouse,
)

_OWNERS: Final = ("scoreform", "quillan", "concord")
_COMPONENTS: Final = ("core", *_OWNERS)
_DISTRIBUTIONS: Final = {
    "scoreform": ("scoreform", "0.13.0"),
    "quillan": ("quillan", "0.10.6"),
    "concord": ("pds-concord", "0.3.4"),
}
_INVOKE_CODES: Final = frozenset(
    {
        "module_operations.evaluated",
        "module_operations.evaluation_unavailable",
        "module_operations.provider_failed",
        "module_operations.result_invalid",
        "module_operations.capability_absent",
        "not_attempted",
    }
)
_RECEIPT_INVOKE_CODES: Final = _INVOKE_CODES | frozenset({"evaluated_partial"})
_DIAG_CODES: Final = frozenset(
    {
        "provider.valid", "provider.entry_point_missing",
        "provider.entry_point_ambiguous", "provider.metadata_invalid",
        "provider.distribution_mismatch", "provider.entry_point_name_invalid",
        "provider.load_failed", "provider.not_callable",
        "provider.call_failed", "provider.profile_invalid",
        "provider.identity_mismatch", "provider.core_incompatible",
        "provider.identity_conflict", "diagnosis_unavailable",
    }
)
_MARKER: Final = "_PDS21_E2B_NATIVE="
_SETUP_MARKER: Final = "_PDS21_E2B_SETUP=ok"
_MAX_FILES: Final = 4096
_MAX_FILE_BYTES: Final = 32 * 1024 * 1024
_MAX_OUTPUT: Final = 4096

E2BCode = Literal[
    "wheelhouse_unavailable", "wheel_evidence_unverified",
    "dependency_download_failed", "disposable_install_failed",
    "dependency_check_failed", "fixture_unavailable",
    "workspace_integrity_failed", "native_result_invalid",
    "native_attention_unavailable", "native_evaluated_read_only",
]


@dataclass(frozen=True, slots=True)
class NativeObservation:
    """Private-free receipt. These are only three approved owner names."""

    code: E2BCode
    owners: tuple[str, ...] = ()

    @property
    def accepted(self) -> bool:
        return self.code == "native_evaluated_read_only"


_SETUP: Final = r'''
from datetime import datetime, timezone
from pathlib import Path

from pds_core.class_metadata import (
    create_class_metadata,
    write_class_metadata_for_class,
)
from pds_core.classes import ensure_class_folder
from pds_core.routes import module_work_collection_dir
from pds_core.school_years import open_school_year
from pds_core.workspace import ensure_workspace_root

root = Path.cwd() / "workspace"
ensure_workspace_root(root)
open_school_year(
    root, "2026-2027", opened_at=datetime(2026, 9, 8, tzinfo=timezone.utc)
)
ensure_class_folder(root, "class_a")
write_class_metadata_for_class(root, create_class_metadata(
    "class_a", "2026-2027", created_at=datetime(2026, 9, 8, tzinfo=timezone.utc),
))
for owner in ("scoreform", "quillan", "concord"):
    module_work_collection_dir(root, "class_a", owner).mkdir(
        parents=True, exist_ok=True
    )
(root / "synthetic_canary.txt").write_bytes(b"PDS21_SYNTHETIC_ONLY\n")
print("_PDS21_E2B_SETUP=ok")
'''

# The child reads ONLY the previously created synthetic workspace. It does
# not create the fixture and does not intentionally write any file. Neither
# private labels/notices nor provider exception text are sent to the parent.
_NATIVE: Final = r'''
import json
import os
import sys
from importlib.metadata import version
from pathlib import Path
from pds_core.classes import class_folder
from pds_core.module_operations import (
    ModuleAttentionReport,
    ModuleOperationsRequest,
    invoke_module_attention,
)
from pds_core.provider_diagnostics import diagnose_selected_core_provider
from pds_core.school_years import get_active_school_year
from pds_core.workspace import resolve_workspace_root

allowed = {
    "scoreform": ("scoreform", "0.13.0"),
    "quillan": ("quillan", "0.10.6"),
    "concord": ("pds-concord", "0.3.4"),
}
owner = sys.argv[1]
if owner not in allowed:
    raise SystemExit(2)
distribution, expected_version = allowed[owner]
result = {
    "owner": owner,
    "diagnostic": "diagnosis_unavailable",
    "invocation": "not_attempted",
    "called": False,
    "summaries": 0,
    "notices": 0,
}
try:
    root = (Path.cwd() / "workspace").resolve(strict=True)
    assert os.environ.get("PDS_WORKSPACE_ROOT") == str(root)
    assert resolve_workspace_root() == root
    assert root.is_dir() and not root.is_symlink()
    assert get_active_school_year(root) == "2026-2027"
    assert class_folder(root, "class_a").class_dir.is_dir()
    assert version("pds-core") == "0.6.7"
    assert version(distribution) == expected_version
    diagnosis = diagnose_selected_core_provider(
        provider_kind="module_operations",
        entry_point_name=owner,
        expected_distribution=distribution,
    )
    result["diagnostic"] = diagnosis.code
    if diagnosis.code == "provider.valid":
        profile = diagnosis.validated_profile
        if profile is not None and profile.module_id == owner:
            request = ModuleOperationsRequest(
                workspace_root=root,
                active_school_year="2026-2027",
                class_id="class_a",
            )
            invocation = invoke_module_attention(profile, request)
            result["invocation"] = invocation.code
            result["called"] = invocation.provider_call_attempted is True
            report = invocation.report
            if isinstance(report, ModuleAttentionReport):
                result["summaries"] = len(report.summaries)
                result["notices"] = len(report.notices)
except Exception:
    result["diagnostic"] = "diagnosis_unavailable"
    result["invocation"] = "not_attempted"
    result["called"] = False
    result["summaries"] = 0
    result["notices"] = 0
print("_PDS21_E2B_NATIVE=" + json.dumps(result, separators=(",", ":")))
'''


def _link_like(path: Path) -> bool:
    """Reject links/junctions without following them into outside data."""
    junction = getattr(path, "is_junction", None)
    return path.is_symlink() or bool(junction is not None and junction())


def _snapshot(root: Path) -> tuple[tuple[str, str, str], ...]:
    """Bounded whole-tree content+path receipt, including directories."""
    if not root.is_dir() or _link_like(root):
        raise ValueError("unsafe_workspace")
    rows: list[tuple[str, str, str]] = []
    for entry in root.rglob("*"):
        if len(rows) >= _MAX_FILES or _link_like(entry):
            raise ValueError("unsafe_workspace")
        relative = entry.relative_to(root).as_posix()
        if entry.is_dir():
            rows.append((relative, "directory", ""))
        elif entry.is_file():
            if entry.stat().st_size > _MAX_FILE_BYTES:
                raise ValueError("unsafe_workspace")
            digest = hashlib.sha256()
            with entry.open("rb") as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    digest.update(chunk)
            rows.append((relative, "file", digest.hexdigest()))
        else:
            raise ValueError("unsafe_workspace")
    return tuple(sorted(rows))


def _decode_native(owner: str, output: str) -> str | None:
    """Parse a single bounded status marker; discard all other owner text."""
    markers = [
        line.partition("=")[2]
        for line in output.splitlines()
        if line.startswith(_MARKER)
    ]
    if len(markers) != 1 or len(markers[0]) > _MAX_OUTPUT:
        return None
    try:
        row = json.loads(markers[0])
        if (
            type(row) is not dict
            or set(row) != {
                "owner", "diagnostic", "invocation", "called",
                "summaries", "notices",
            }
            or row["owner"] != owner
            or type(row["diagnostic"]) is not str
            or row["diagnostic"] not in _DIAG_CODES
            or type(row["invocation"]) is not str
            or row["invocation"] not in _INVOKE_CODES
            or type(row["called"]) is not bool
            or type(row["summaries"]) is not int
            or type(row["notices"]) is not int
            or not 0 <= row["summaries"] <= 32
            or not 0 <= row["notices"] <= 16
        ):
            return None
        if row["diagnostic"] != "provider.valid" and (
            row["invocation"] != "not_attempted" or row["called"]
        ):
            return None
        invoked = row["invocation"]
        if invoked == "module_operations.evaluated":
            if not row["called"] or row["diagnostic"] != "provider.valid":
                return None
            if row["notices"]:
                invoked = "evaluated_partial"
        elif invoked == "module_operations.evaluation_unavailable":
            if not row["called"] or row["summaries"]:
                return None
        elif row["summaries"] or row["notices"]:
            # A failed/non-invoked result cannot claim a validated report.
            return None
        return f"{owner}:{row['diagnostic']}:{invoked}"
    except (TypeError, ValueError, KeyError):
        return None


def _valid_owner_receipt(owner: str, row: object) -> bool:
    """Permit only fixed local refusal tokens or bounded Core codes."""
    if type(row) is not str:
        return False
    parts = row.split(":")
    if len(parts) == 2:
        return parts == [
            owner, "fixture_unavailable"
        ] or parts == [
            owner, "workspace_mutated"
        ] or parts == [
            owner, "native_result_invalid"
        ]
    if len(parts) != 3 or parts[0] != owner:
        return False
    if parts[1] not in _DIAG_CODES or parts[2] not in _RECEIPT_INVOKE_CODES:
        return False
    if parts[1] != "provider.valid" and parts[2] != "not_attempted":
        return False
    if parts[2] in {
        "module_operations.evaluated", "evaluated_partial",
        "module_operations.evaluation_unavailable",
    } and parts[1] != "provider.valid":
        return False
    return True


def _run(
    python: Path, args: list[str], root: Path, env: dict[str, str],
    *, timeout: int,
) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(
            [str(python), "-I", *args],
            cwd=root, env=env, capture_output=True, text=True,
            check=False, timeout=timeout,
        )
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def _native_disposable(
    wheelhouse: Path, specs: tuple[OfficialWheel, ...],
) -> NativeObservation:
    """Network allowed for *binary dependencies only*, via explicit CLI gate."""
    try:
        with tempfile.TemporaryDirectory(prefix="pds21_e2b_native_") as temp:
            scratch = Path(temp)
            wheels = scratch / "wheels"
            dependencies = scratch / "dependencies"
            home = scratch / "home"
            envpath = scratch / "venv"
            for directory in (wheels, dependencies, home):
                directory.mkdir()
            for spec in specs:
                shutil.copyfile(
                    wheelhouse / spec.filename, wheels / spec.filename
                )
                verified = inspect_official_wheel(wheels, spec)
                if verified.status != "verified_metadata":
                    return NativeObservation("wheel_evidence_unverified")

            venv.EnvBuilder(with_pip=True).create(envpath)
            python = envpath / (
                "Scripts/python.exe" if os.name == "nt" else "bin/python"
            )
            env = _disposable_environment(home)
            env.pop("PIP_NO_INDEX", None)
            local_wheels = [str(wheels / spec.filename) for spec in specs]
            download = _run(
                python,
                [
                    "-m", "pip", "download", "--isolated",
                    "--only-binary=:all:", "--no-cache-dir",
                    "--index-url", "https://pypi.org/simple",
                    "--dest", str(dependencies), *local_wheels,
                ],
                scratch, env, timeout=360,
            )
            if download is None or download.returncode != 0:
                return NativeObservation("dependency_download_failed")

            install = _run(
                python,
                [
                    "-m", "pip", "install", "--isolated",
                    "--no-index", "--no-cache-dir", "--no-compile",
                    "--find-links", str(dependencies), *local_wheels,
                ],
                scratch, env, timeout=240,
            )
            if install is None or install.returncode != 0:
                return NativeObservation("disposable_install_failed")
            checked = _run(
                python, ["-m", "pip", "check"], scratch, env, timeout=60
            )
            if checked is None or checked.returncode != 0:
                return NativeObservation("dependency_check_failed")

            rows: list[str] = []
            incomplete = False
            for owner in _OWNERS:
                case = scratch / ("case_" + owner)
                case.mkdir()
                workspace = (case / "workspace").resolve()
                scope_env = dict(env)
                scope_env["PDS_WORKSPACE_ROOT"] = str(workspace)
                setup = _run(
                    python, ["-B", "-c", _SETUP],
                    case, scope_env, timeout=60,
                )
                if (
                    setup is None or setup.returncode != 0
                    or setup.stdout.strip() != _SETUP_MARKER
                ):
                    rows.append(owner + ":fixture_unavailable")
                    incomplete = True
                    continue

                before = _snapshot(workspace)
                invoked = _run(
                    python, ["-B", "-c", _NATIVE, owner],
                    case, scope_env, timeout=120,
                )
                after = _snapshot(workspace)
                if before != after:
                    rows.append(owner + ":workspace_mutated")
                    incomplete = True
                    continue
                if invoked is None or invoked.returncode != 0:
                    rows.append(owner + ":native_result_invalid")
                    incomplete = True
                    continue
                qualified = _decode_native(owner, invoked.stdout)
                if qualified is None:
                    rows.append(owner + ":native_result_invalid")
                    incomplete = True
                    continue
                rows.append(qualified)
                if qualified != (
                    f"{owner}:provider.valid:module_operations.evaluated"
                ):
                    incomplete = True
            return NativeObservation(
                "native_attention_unavailable"
                if incomplete else "native_evaluated_read_only",
                tuple(rows),
            )
    except (OSError, ValueError, RuntimeError):
        return NativeObservation("workspace_integrity_failed")


def inspect_native_attention(
    wheelhouse: Path,
    *,
    wheel_inspector: Callable[[Path, OfficialWheel], WheelEvidence] = (
        inspect_official_wheel
    ),
    execute: Callable[
        [Path, tuple[OfficialWheel, ...]], NativeObservation
    ] = _native_disposable,
) -> NativeObservation:
    """Refuse a wrong official wheel BEFORE installing or executing Python."""
    if not _safe_wheelhouse(wheelhouse):
        return NativeObservation("wheelhouse_unavailable")
    try:
        specs = tuple(_RELEASE_BY_COMPONENT[name] for name in _COMPONENTS)
        for spec in specs:
            evidence = wheel_inspector(wheelhouse, spec)
            if (
                not isinstance(evidence, WheelEvidence)
                or evidence.status != "verified_metadata"
                or evidence.component != spec.component
                or evidence.version != spec.version
                or evidence.sha256 != spec.digest
            ):
                return NativeObservation("wheel_evidence_unverified")
        observed = execute(wheelhouse, specs)
        if not isinstance(observed, NativeObservation):
            return NativeObservation("native_result_invalid")
        if observed.code == "native_evaluated_read_only":
            expected = tuple(
                f"{owner}:provider.valid:module_operations.evaluated"
                for owner in _OWNERS
            )
            if observed.owners != expected:
                return NativeObservation("native_result_invalid")
        elif observed.code == "native_attention_unavailable":
            if (
                len(observed.owners) != len(_OWNERS)
                or any(
                    not _valid_owner_receipt(owner, row)
                    for row, owner in zip(observed.owners, _OWNERS)
                )
            ):
                return NativeObservation("native_result_invalid")
        elif observed.owners:
            return NativeObservation("native_result_invalid")
        return observed
    except Exception:
        return NativeObservation("native_result_invalid")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheelhouse", type=Path, required=True)
    parser.add_argument(
        "--allow-index-dependencies", action="store_true", required=True,
        help="opt in to PyPI binary dependency resolution into temporary files",
    )
    parser.add_argument(
        "--run-native-attention", action="store_true", required=True,
        help="opt in to real owner attention callbacks on synthetic data only",
    )
    args = parser.parse_args(argv)
    result = inspect_native_attention(args.wheelhouse)
    print("PDS21_E2B_DISPOSABLE " + result.code)
    for row in result.owners:
        print("PDS21_E2B_OWNER " + row)
    return 0 if result.accepted else 1


if __name__ == "__main__":
    raise SystemExit(main())
