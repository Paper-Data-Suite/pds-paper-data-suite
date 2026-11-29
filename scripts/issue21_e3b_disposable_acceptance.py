"""Suite #21 E3B: explicit disposable native selected-owner acceptance.

Never upgrades the running Suite interpreter or selects a real teacher
workspace. Four exact official release wheels are rehashed before execution.
Transitive dependencies are downloaded from PyPI into a throwaway venv; those
dependency wheels are NOT independently SHA pinned. A venv is NOT a sandbox.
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
from scripts.issue21_disposable_selected_profiles import (
    _disposable_environment,
)
from scripts.issue21_native_attention_acceptance import (
    _run,
    _snapshot,
    _SETUP,
    _SETUP_MARKER,
)
from scripts.issue21_scoreform_offline_preflight import (
    _RELEASE_BY_COMPONENT,
    _safe_wheelhouse,
)

_OWNERS: Final = ("scoreform", "quillan", "concord")
_COMPONENTS: Final = ("core", *_OWNERS)
_PREFIX: Final = "_PDS21_E3B_RECEIPT="
_SUCCESS: Final = tuple(f"{o}:evaluated" for o in _OWNERS)
_ALLOWED_STATUSES: Final = frozenset(
    {
        "metadata_unqualified", "custody_unqualified",
        "diagnosis_unqualified", "capability_absent", "scope_changed",
        "provider_failed", "result_invalid", "evaluation_unavailable",
        "evaluated_partial", "evaluated",
    }
)

E3BCode = Literal[
    "wheelhouse_unavailable", "wheel_evidence_unverified",
    "dependency_install_failed", "dependency_check_failed",
    "synthetic_fixture_failed", "synthetic_workspace_mutated",
    "native_result_invalid", "native_partial",
    "selected_evaluated_synthetic",
]


@dataclass(frozen=True, slots=True)
class DisposableSelectedReceipt:
    """Bounded owner/category statuses, never teacher or provider text."""

    code: E3BCode
    owners: tuple[str, ...] = ()

    @property
    def accepted(self) -> bool:
        return self.code == "selected_evaluated_synthetic"


# This is executed with -I in the clean disposable interpreter. The Suite
# checkout is an explicitly named source root, NOT an inherited PYTHONPATH.
# It invokes only the genuine Core-selected owners on the synthetic fixture.
_CHILD: Final = '''
import json
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
from paper_data_suite.module_attention_explicit_evaluation import (
    evaluate_explicit_selected_attention,
)

root = (Path.cwd() / "workspace").resolve(strict=True)
args = dict(
    teacher_confirmed=True,
    wheelhouse=Path(sys.argv[2]),
    workspace_root=root,
    active_school_year="2026-2027",
    class_id="class_a",
    requested_owners=("scoreform", "quillan", "concord"),
)
refused = evaluate_explicit_selected_attention(
    **dict(args, teacher_confirmed=False)
)
if refused.code != "approval_required" or refused.display is not None:
    raise SystemExit(3)
observed = evaluate_explicit_selected_attention(**args)
rows = [[item.owner, item.code] for item in observed.owners]
display = observed.display
receipt = {
    "code": observed.code,
    "owners": rows,
    "display_rows": len(display.rows) if display is not None else 0,
    "evaluated": display.evaluated_modules if display is not None else -1,
    "coverage": display.coverage if display is not None else "unavailable",
}
print("_PDS21_E3B_RECEIPT=" + json.dumps(receipt, separators=(",", ":")))
'''


def _decode(raw: str) -> DisposableSelectedReceipt:
    markers = [
        line.partition("=")[2]
        for line in raw.splitlines()
        if line.startswith(_PREFIX)
    ]
    if len(markers) != 1 or len(markers[0]) > 2048:
        return DisposableSelectedReceipt("native_result_invalid")
    try:
        parsed = json.loads(markers[0])
        if (
            type(parsed) is not dict
            or set(parsed) != {
                "code", "owners", "display_rows", "evaluated", "coverage"
            }
            or parsed["code"] not in {
                "selected_evaluated", "selected_partial"
            }
            or type(parsed["owners"]) is not list
            or len(parsed["owners"]) != len(_OWNERS)
            or type(parsed["display_rows"]) is not int
            or parsed["display_rows"] != 6
            or type(parsed["evaluated"]) is not int
            or not 0 <= parsed["evaluated"] <= 3
            or parsed["coverage"] not in {"partial", "none_evaluated"}
        ):
            return DisposableSelectedReceipt("native_result_invalid")
        normalized: list[str] = []
        evaluated = 0
        for index, row in enumerate(parsed["owners"]):
            if (
                type(row) is not list or len(row) != 2
                or type(row[0]) is not str or row[0] != _OWNERS[index]
                or type(row[1]) is not str
                or row[1] not in _ALLOWED_STATUSES
            ):
                return DisposableSelectedReceipt("native_result_invalid")
            evaluated += row[1] == "evaluated"
            normalized.append(row[0] + ":" + row[1])
        owners = tuple(normalized)
        if evaluated != parsed["evaluated"]:
            return DisposableSelectedReceipt("native_result_invalid")
        if parsed["code"] == "selected_evaluated":
            if owners != _SUCCESS or parsed["coverage"] != "partial":
                return DisposableSelectedReceipt("native_result_invalid")
            return DisposableSelectedReceipt(
                "selected_evaluated_synthetic", owners
            )
        if owners == _SUCCESS or (
            parsed["coverage"] == "none_evaluated" and evaluated != 0
        ):
            return DisposableSelectedReceipt("native_result_invalid")
        return DisposableSelectedReceipt("native_partial", owners)
    except (TypeError, ValueError, KeyError):
        return DisposableSelectedReceipt("native_result_invalid")


def _disposable_run(
    wheelhouse: Path, specs: tuple[OfficialWheel, ...],
) -> DisposableSelectedReceipt:
    try:
        with tempfile.TemporaryDirectory(prefix="pds21_e3b_") as temp:
            scratch = Path(temp)
            home = scratch / "home"
            wheels = scratch / "wheels"
            venv_path = scratch / "venv"
            case = scratch / "case"
            for folder in (home, wheels, case):
                folder.mkdir()
            for spec in specs:
                shutil.copyfile(wheelhouse / spec.filename, wheels / spec.filename)
                if inspect_official_wheel(wheels, spec).status != (
                    "verified_metadata"
                ):
                    return DisposableSelectedReceipt("wheel_evidence_unverified")
            venv.EnvBuilder(with_pip=True).create(venv_path)
            python = venv_path / (
                "Scripts/python.exe" if os.name == "nt" else "bin/python"
            )
            env = _disposable_environment(home)
            env.pop("PIP_NO_INDEX", None)
            installed = _run(
                python,
                [
                    "-m", "pip", "install", "--isolated", "--no-cache-dir",
                    "--only-binary=:all:",
                    *(str(wheels / spec.filename) for spec in specs),
                    "packaging>=24,<27", "cryptography>=45,<47",
                ],
                scratch, env, timeout=360,
            )
            if installed is None or installed.returncode != 0:
                return DisposableSelectedReceipt("dependency_install_failed")
            checked = _run(
                python, ["-m", "pip", "check"], scratch, env, timeout=60
            )
            if checked is None or checked.returncode != 0:
                return DisposableSelectedReceipt("dependency_check_failed")
            scope_env = dict(env)
            scope_env["PDS_WORKSPACE_ROOT"] = str(case / "workspace")
            setup = _run(
                python, ["-B", "-c", _SETUP],
                case, scope_env, timeout=60,
            )
            if (
                setup is None or setup.returncode != 0
                or setup.stdout.strip() != _SETUP_MARKER
            ):
                return DisposableSelectedReceipt("synthetic_fixture_failed")
            root = case / "workspace"
            before = _snapshot(root)
            source_root = Path(__file__).resolve().parent.parent
            execution = _run(
                python, [
                    "-B", "-c", _CHILD, str(source_root), str(wheels)
                ],
                case, scope_env, timeout=120,
            )
            after = _snapshot(root)
            if before != after:
                return DisposableSelectedReceipt("synthetic_workspace_mutated")
            if execution is None or execution.returncode != 0:
                return DisposableSelectedReceipt("native_result_invalid")
            return _decode(execution.stdout)
    except (OSError, ValueError, RuntimeError):
        return DisposableSelectedReceipt("native_result_invalid")


def inspect_disposable_explicit_attention(
    wheelhouse: Path,
    *,
    wheel_inspector: Callable[[Path, OfficialWheel], WheelEvidence] = (
        inspect_official_wheel
    ),
    runner: Callable[
        [Path, tuple[OfficialWheel, ...]], DisposableSelectedReceipt
    ] = _disposable_run,
) -> DisposableSelectedReceipt:
    """Verify exact wheel evidence before optional native code execution."""
    if not _safe_wheelhouse(wheelhouse):
        return DisposableSelectedReceipt("wheelhouse_unavailable")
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
                return DisposableSelectedReceipt("wheel_evidence_unverified")
        result = runner(wheelhouse, specs)
        if not isinstance(result, DisposableSelectedReceipt):
            return DisposableSelectedReceipt("native_result_invalid")
        if result.code == "selected_evaluated_synthetic":
            if result.owners != _SUCCESS:
                return DisposableSelectedReceipt("native_result_invalid")
        elif result.code == "native_partial":
            if (
                len(result.owners) != len(_OWNERS)
                or any(
                    type(row) is not str or not row.startswith(owner + ":")
                    or row.partition(":")[2] not in _ALLOWED_STATUSES
                    for owner, row in zip(_OWNERS, result.owners)
                )
                or result.owners == _SUCCESS
            ):
                return DisposableSelectedReceipt("native_result_invalid")
        elif result.owners:
            return DisposableSelectedReceipt("native_result_invalid")
        return result
    except Exception:
        return DisposableSelectedReceipt("native_result_invalid")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheelhouse", type=Path, required=True)
    parser.add_argument(
        "--allow-index-dependencies", action="store_true", required=True
    )
    parser.add_argument(
        "--run-selected-attention", action="store_true", required=True
    )
    args = parser.parse_args(argv)
    result = inspect_disposable_explicit_attention(args.wheelhouse)
    print("PDS21_E3B_DISPOSABLE " + result.code)
    for row in result.owners:
        print("PDS21_E3B_OWNER " + row)
    return 0 if result.accepted else 1


if __name__ == "__main__":
    raise SystemExit(main())
