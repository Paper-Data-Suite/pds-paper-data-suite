"""E3B disposable worker refusal tests; never download or load producers."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts import issue21_e3b_disposable_acceptance as probe
from scripts.issue16_official_wheel_acceptance import OfficialWheel, WheelEvidence


def _wheel(_root: Path, spec: OfficialWheel) -> WheelEvidence:
    return WheelEvidence(
        component=spec.component, version=spec.version,
        sha256=spec.digest, status="verified_metadata",
    )


def _success(
    _root: Path, specs: tuple[OfficialWheel, ...],
) -> probe.DisposableSelectedReceipt:
    assert tuple(s.component for s in specs) == (
        "core", "scoreform", "quillan", "concord"
    )
    assert tuple(s.version for s in specs) == (
        "0.6.7", "0.13.0", "0.10.6", "0.3.4"
    )
    return probe.DisposableSelectedReceipt(
        "selected_evaluated_synthetic",
        (
            "scoreform:evaluated", "quillan:evaluated",
            "concord:evaluated",
        ),
    )


def test_exact_official_wheels_required_for_explicit_disposable(
    tmp_path: Path,
) -> None:
    visited: list[str] = []

    def wheel(root: Path, spec: OfficialWheel) -> WheelEvidence:
        assert root == tmp_path
        visited.append(spec.component)
        return _wheel(root, spec)

    result = probe.inspect_disposable_explicit_attention(
        tmp_path, wheel_inspector=wheel, runner=_success,
    )
    assert result.accepted
    assert visited == ["core", "scoreform", "quillan", "concord"]


@pytest.mark.parametrize("owner", ("core", "scoreform", "quillan", "concord"))
def test_invalid_wheel_cannot_start_native_worker(
    tmp_path: Path, owner: str,
) -> None:
    called: list[str] = []

    def wrong(root: Path, spec: OfficialWheel) -> WheelEvidence:
        if spec.component == owner:
            return WheelEvidence(
                component=spec.component, version=spec.version,
                sha256="INVALID", status="verified_metadata",
            )
        return _wheel(root, spec)

    def runner(
        root: Path, specs: tuple[OfficialWheel, ...]
    ) -> probe.DisposableSelectedReceipt:
        called.append("native")
        return _success(root, specs)

    result = probe.inspect_disposable_explicit_attention(
        tmp_path, wheel_inspector=wrong, runner=runner
    )
    assert result.code == "wheel_evidence_unverified"
    assert called == []


def test_forged_success_receipt_refused(tmp_path: Path) -> None:
    def forged(
        root: Path, specs: tuple[OfficialWheel, ...]
    ) -> probe.DisposableSelectedReceipt:
        return probe.DisposableSelectedReceipt(
            "selected_evaluated_synthetic",
            (
                "scoreform:evaluated",
                "quillan:evaluated",
                "portia:evaluated",
            ),
        )

    result = probe.inspect_disposable_explicit_attention(
        tmp_path, wheel_inspector=_wheel, runner=forged,
    )
    assert result.code == "native_result_invalid"
    assert result.owners == ()


def _payload(
    *,
    code: str = "selected_evaluated",
    statuses: tuple[str, ...] = ("evaluated", "evaluated", "evaluated"),
    evaluated: int = 3,
) -> str:
    return probe._PREFIX + json.dumps(
        {
            "code": code,
            "owners": list(zip(probe._OWNERS, statuses)),
            "display_rows": 6,
            "evaluated": evaluated,
            "coverage": "partial" if evaluated else "none_evaluated",
        }
    )


def test_positive_marker_parses_only_static_approved_statuses() -> None:
    decoded = probe._decode(_payload())
    assert decoded.code == "selected_evaluated_synthetic"
    assert decoded.owners == (
        "scoreform:evaluated", "quillan:evaluated", "concord:evaluated"
    )


def test_partial_result_never_becomes_success() -> None:
    decoded = probe._decode(
        _payload(
            code="selected_partial",
            statuses=("evaluated", "provider_failed", "evaluated"),
            evaluated=2,
        )
    )
    assert decoded.code == "native_partial"
    assert not decoded.accepted
    assert decoded.owners[1] == "quillan:provider_failed"


@pytest.mark.parametrize(
    "raw",
    [
        _payload() + "\n" + _payload(),
        _payload().replace("scoreform", "foreign", 1),
        _payload().replace("evaluated", "PRIVATE_STUDENT", 1),
        _payload(evaluated=2),
        _payload(code="selected_partial"),
        "provider private data only",
    ],
)
def test_hostile_or_inconsistent_stdout_refused(raw: str) -> None:
    assert probe._decode(raw).code == "native_result_invalid"


def test_cli_requires_both_explicit_opt_ins(tmp_path: Path) -> None:
    for args in (
        [],
        ["--wheelhouse", str(tmp_path)],
        ["--wheelhouse", str(tmp_path), "--allow-index-dependencies"],
        ["--wheelhouse", str(tmp_path), "--run-selected-attention"],
    ):
        with pytest.raises(SystemExit) as failure:
            probe.main(args)
        assert failure.value.code == 2


def test_source_worker_refuses_without_intent_and_never_calls_actions() -> None:
    assert "teacher_confirmed=False" in probe._CHILD
    assert "teacher_confirmed=True" in probe._CHILD
    assert "invoke_module_readiness" not in probe._CHILD
    assert "owner_action" not in probe._CHILD
    assert "_PDS21_E3B_RECEIPT=" in probe._CHILD
    assert "PDS_WORKSPACE_ROOT" in probe._disposable_run.__code__.co_consts
    # Only a synthetic root is selected by the parent process.
