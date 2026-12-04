"""Issue #27: installed-wheel teacher-journey preflight stays source-free."""

from __future__ import annotations

import json
from pathlib import Path

from scripts.issue27_installed_teacher_home_acceptance import (
    _CHILD,
    _MARKER,
    _OWNERS,
    _validate_receipt,
    run_installed_acceptance,
    run_managed_bootstrap_acceptance,
)


def test_exact_installed_teacher_receipt() -> None:
    row = {
        "installed": True,
        "cancelled": True,
        "evaluated": 3,
        "coverage": "partial",
        "private_text": False,
        "actions_executed": False,
    }
    assert _validate_receipt(
        _MARKER + json.dumps(row, separators=(",", ":")) + "\n"
    )
    assert not _validate_receipt(
        _MARKER + json.dumps(row) + "\n" + _MARKER + json.dumps(row)
    )
    assert not _validate_receipt(
        _MARKER + json.dumps(dict(row, evaluated=6))
    )
    assert not _validate_receipt(
        _MARKER + json.dumps(dict(row, actions_executed=True))
    )
    assert not _validate_receipt(
        _MARKER + json.dumps(dict(row, private_text=True))
    )
    assert not _validate_receipt(_MARKER + "{PRIVATE_STUDENT_NAME}")


def test_installed_child_does_not_import_checkout_or_execute_other_actions() -> None:
    assert _OWNERS == ("core", "scoreform", "quillan", "concord")
    assert "sys.path.insert" not in _CHILD
    assert "source_shadowing_refused" in _CHILD
    assert "teacher_home_nonzero" in _CHILD
    assert "cancel_not_honored" in _CHILD
    assert "cancel_invoked_evaluation" in _CHILD
    assert "refuse_action" in _CHILD
    assert "Coverage: 3/6 modules evaluated (partial)" in _CHILD
    assert "PDS_WORKSPACE_ROOT" in _CHILD


def test_invalid_artifacts_refuse_before_any_download_or_venv(
    tmp_path: Path,
) -> None:
    assert run_installed_acceptance(
        tmp_path / "missing.whl", wheelhouse=None, allow_download=True
    ) == "suite_wheel_invalid"
    malformed = tmp_path / "not_suite.whl"
    malformed.write_text("not a wheel", encoding="utf-8")
    assert run_installed_acceptance(
        malformed, wheelhouse=None, allow_download=True
    ) == "suite_wheel_invalid"
    candidate = tmp_path / "paper_data_suite-invalid.whl"
    candidate.write_bytes(b"fictional")
    assert run_installed_acceptance(
        candidate, wheelhouse=None, allow_download=False
    ) == "wheelhouse_required"


def test_managed_journey_refuses_uninstalled_target(tmp_path: Path) -> None:
    assert run_managed_bootstrap_acceptance(tmp_path) == (
        "managed_environment_invalid"
    )
