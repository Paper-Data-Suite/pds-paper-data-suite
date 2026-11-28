"""Suite #21 E1 offline selected-profile qualification and refusal tests.

Synthetic tests NEVER create a disposable venv or load real optional modules.
The explicitly invoked CLI handles actual verified wheel execution.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pytest

from scripts import issue21_disposable_selected_profiles as probe
from scripts.issue16_official_wheel_acceptance import OfficialWheel, WheelEvidence

VALID_PROFILES = (
    "scoreform:provider.valid",
    "quillan:provider.valid",
    "concord:provider.valid",
)


def _wheel(_directory: Path, spec: OfficialWheel) -> WheelEvidence:
    return WheelEvidence(
        component=spec.component, version=spec.version,
        sha256=spec.digest, status="verified_metadata",
    )


def _smoke_ok(
    _directory: Path, specs: tuple[OfficialWheel, ...]
) -> probe.E1Observation:
    assert [spec.component for spec in specs] == [
        "core", "scoreform", "quillan", "concord"
    ]
    assert [spec.version for spec in specs] == [
        "0.6.7", "0.13.0", "0.10.6", "0.3.4"
    ]
    return probe.E1Observation("selected_profiles_valid", VALID_PROFILES)


def test_exact_core_plus_three_owners_without_writing_wheelhouse(
    tmp_path: Path,
) -> None:
    marker = tmp_path / "pre_existing.txt"
    marker.write_text("synthetic private fixture", encoding="utf-8")
    before = hashlib.sha256(marker.read_bytes()).hexdigest()
    visited: list[str] = []

    def check(directory: Path, spec: OfficialWheel) -> WheelEvidence:
        assert directory == tmp_path
        visited.append(spec.component)
        return _wheel(directory, spec)

    outcome = probe.inspect_disposable_selected_profiles(
        tmp_path, wheel_inspector=check, smoke=_smoke_ok
    )
    assert outcome.all_valid
    assert outcome.profiles == VALID_PROFILES
    assert visited == ["core", "scoreform", "quillan", "concord"]
    assert hashlib.sha256(marker.read_bytes()).hexdigest() == before
    assert [p.name for p in tmp_path.iterdir()] == ["pre_existing.txt"]
    assert "synthetic private fixture" not in repr(outcome)
    assert str(tmp_path) not in repr(outcome)


@pytest.mark.parametrize("path_type", ["missing", "relative", "root"])
def test_invalid_wheelhouse_fails_before_any_inspector(
    tmp_path: Path, path_type: str,
) -> None:
    calls: list[str] = []

    def forbidden(directory: Path, spec: OfficialWheel) -> WheelEvidence:
        calls.append(spec.component)
        return _wheel(directory, spec)

    candidate = (
        tmp_path / "missing" if path_type == "missing"
        else Path("relative") if path_type == "relative"
        else Path(tmp_path.anchor)
    )
    outcome = probe.inspect_disposable_selected_profiles(
        candidate, wheel_inspector=forbidden, smoke=_smoke_ok
    )
    assert outcome.code == "wheelhouse_unavailable"
    assert calls == []


@pytest.mark.parametrize(
    "bad_owner", ["core", "scoreform", "quillan", "concord"]
)
def test_bad_wheel_digest_prevents_all_optional_factory_execution(
    tmp_path: Path, bad_owner: str,
) -> None:
    called: list[str] = []

    def check(directory: Path, spec: OfficialWheel) -> WheelEvidence:
        if spec.component == bad_owner:
            return WheelEvidence(
                component=spec.component, version=spec.version,
                sha256=spec.digest, status="digest_mismatch",
            )
        return _wheel(directory, spec)

    def forbidden(
        directory: Path, specs: tuple[OfficialWheel, ...]
    ) -> probe.E1Observation:
        called.append("smoke")
        return _smoke_ok(directory, specs)

    outcome = probe.inspect_disposable_selected_profiles(
        tmp_path, wheel_inspector=check, smoke=forbidden
    )
    assert outcome.code == "wheel_evidence_unverified"
    assert called == []


def test_forged_wheel_evidence_refused(tmp_path: Path) -> None:
    def forged(directory: Path, spec: OfficialWheel) -> WheelEvidence:
        if spec.component == "quillan":
            return WheelEvidence(
                component="foreign", version=spec.version,
                sha256=spec.digest, status="verified_metadata",
            )
        return _wheel(directory, spec)

    outcome = probe.inspect_disposable_selected_profiles(
        tmp_path, wheel_inspector=forged, smoke=_smoke_ok
    )
    assert outcome.code == "wheel_evidence_unverified"


def test_inspector_error_is_not_printed_or_returned(tmp_path: Path) -> None:
    def explode(directory: Path, spec: OfficialWheel) -> WheelEvidence:
        raise RuntimeError("PRIVATE_TEACHER_DATA")

    result = probe.inspect_disposable_selected_profiles(
        tmp_path, wheel_inspector=explode, smoke=_smoke_ok
    )
    assert result.code == "disposable_probe_failed"
    assert "PRIVATE_TEACHER_DATA" not in repr(result)


@pytest.mark.parametrize(
    "rows",
    [
        (),
        ("scoreform:provider.valid",),
        ("scoreform:provider.valid", "quillan:provider.valid"),
        ("scoreform:provider.valid", "quillan:provider.valid",
         "foreign:provider.valid"),
        ("scoreform:provider.valid", "scoreform:provider.valid",
         "concord:provider.valid"),
        ("scoreform:provider.valid", "quillan:SECRET",
         "concord:provider.valid"),
        ("scoreform:provider.valid", "quillan:provider.valid",
         "concord:provider.valid", "foreign:provider.valid"),
    ],
)
def test_forged_or_incomplete_success_fails_closed(
    tmp_path: Path, rows: tuple[str, ...],
) -> None:
    def forged(
        directory: Path, specs: tuple[OfficialWheel, ...]
    ) -> probe.E1Observation:
        return probe.E1Observation("selected_profiles_valid", rows)

    result = probe.inspect_disposable_selected_profiles(
        tmp_path, wheel_inspector=_wheel, smoke=forged
    )
    assert result.code == "profile_result_invalid"


def test_partial_owner_failure_remains_explicit(tmp_path: Path) -> None:
    def partial(
        directory: Path, specs: tuple[OfficialWheel, ...]
    ) -> probe.E1Observation:
        return probe.E1Observation(
            "profile_not_qualified",
            (
                "scoreform:provider.valid",
                "quillan:provider.load_failed",
                "concord:provider.valid",
            ),
        )

    result = probe.inspect_disposable_selected_profiles(
        tmp_path, wheel_inspector=_wheel, smoke=partial
    )
    assert result.code == "profile_not_qualified"
    assert not result.all_valid
    assert result.profiles[1] == "quillan:provider.load_failed"


def test_isolated_child_uses_new_core_exact_owner_api_only() -> None:
    assert "diagnose_selected_core_provider(" in probe._CHILD
    assert "diagnose_core_providers(" not in probe._CHILD
    assert "invoke_module_attention" not in probe._CHILD
    assert "invoke_module_readiness" not in probe._CHILD
    assert "workspace_root" not in probe._CHILD
    assert "from paper_data_suite" not in probe._CHILD


def test_child_environment_does_not_inherit_tokens_or_workspace_hints(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PDS_WORKSPACE", "SECRET_WORKSPACE")
    monkeypatch.setenv("PYTHONPATH", "SECRET_REPO")
    monkeypatch.setenv("GITHUB_TOKEN", "SECRET_TOKEN")
    environment = probe._disposable_environment(tmp_path)
    assert "PDS_WORKSPACE" not in environment
    assert "PYTHONPATH" not in environment
    assert "GITHUB_TOKEN" not in environment
    assert environment["HOME"] == str(tmp_path)
    assert environment["PIP_NO_INDEX"] == "1"


def test_module_import_never_loads_a_producer() -> None:
    before = {
        name for name in sys.modules
        if name.split(".", 1)[0] in {"scoreform", "quillan", "concord"}
    }
    assert probe._OWNERS == ("scoreform", "quillan", "concord")
    after = {
        name for name in sys.modules
        if name.split(".", 1)[0] in {"scoreform", "quillan", "concord"}
    }
    assert before == after


def test_cli_explicit_success_is_private_safe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def accepted(_wheelhouse: Path) -> probe.E1Observation:
        return probe.E1Observation("selected_profiles_valid", VALID_PROFILES)

    monkeypatch.setattr(probe, "inspect_disposable_selected_profiles", accepted)
    assert probe.main([
        "--wheelhouse", str(tmp_path), "--run-selected-profiles"
    ]) == 0
    assert capsys.readouterr().out == (
        "PDS21_E1_DISPOSABLE selected_profiles_valid\n"
        "PDS21_E1_SELECTED scoreform:provider.valid\n"
        "PDS21_E1_SELECTED quillan:provider.valid\n"
        "PDS21_E1_SELECTED concord:provider.valid\n"
    )


def test_cli_refuses_missing_execution_opt_in(tmp_path: Path) -> None:
    with pytest.raises(SystemExit) as failure:
        probe.main(["--wheelhouse", str(tmp_path)])
    assert failure.value.code == 2
