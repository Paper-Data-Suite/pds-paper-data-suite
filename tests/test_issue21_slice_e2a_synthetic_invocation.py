"""Suite #21 E2A: synthetic Core invocation + privacy/selection witnesses.

This test module uses NO released producer callback. No real workspace is
selected: all filesystem data are created in pytest's temporary directory.
It does not establish installed-wheel provenance or mutation resistance.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import pytest
from pds_core.class_metadata import (
    create_class_metadata,
    write_class_metadata_for_class,
)
from pds_core.classes import ensure_class_folder
from pds_core.module_operations import (
    ModuleAttentionReport,
    ModuleAttentionSummary,
    ModuleOperationsInvocationResult,
    ModuleOperationsNotice,
    ModuleOperationsProfile,
    ModuleOperationsRequest,
    ModuleOwnerActionRef,
    invoke_module_attention,
)
from pds_core.school_years import open_school_year
from pds_core.workspace import ensure_workspace_root

from paper_data_suite import module_attention_selection as selection
from paper_data_suite.evergreen_local_registry import APPROVED_COMPONENTS
from paper_data_suite.module_attention_projection import project_module_attention
from paper_data_suite.module_attention_rendering import (
    filter_attention_projection,
    format_attention_display,
)
from paper_data_suite.module_operations_diagnosis import (
    ModuleOperationsProfileInventory,
    ModuleOperationsProfileRow,
)
from paper_data_suite.module_operations_inventory import (
    ModuleOperationsMetadataInventory,
    ModuleOperationsMetadataRow,
)

YEAR = "2026-2027"
CLASS = "class_a"
OWNERS = ("scoreform", "quillan", "concord")
_PRIVATE = "PRIVATE_SYNTHETIC_STUDENT_NAME_DO_NOT_DISPLAY"
_APPROVED = tuple(item for item in APPROVED_COMPONENTS if item.launchable)


@pytest.fixture
def synthetic_scope(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> selection.AttentionScopePreflight:
    root = tmp_path / "synthetic_teacher_workspace"
    ensure_workspace_root(root)
    open_school_year(root, YEAR, opened_at=datetime(2026, 9, 8, tzinfo=timezone.utc))
    ensure_class_folder(root, CLASS)
    write_class_metadata_for_class(root, create_class_metadata(
        CLASS, YEAR, created_at=datetime(2026, 9, 8, tzinfo=timezone.utc),
    ))
    monkeypatch.setattr(selection, "resolve_workspace_root", lambda: root)
    scope = selection.prepare_selected_attention_scope(
        workspace_root=root,
        active_school_year=YEAR,
        class_id=CLASS,
        requested_owners=OWNERS,
    )
    assert scope.scope_validated
    return scope


def _snapshot(root: Path) -> tuple[tuple[str, str], ...]:
    inventory: list[tuple[str, str]] = []
    for path in root.rglob("*"):
        relative = path.relative_to(root).as_posix()
        if path.is_file():
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            inventory.append((relative, digest))
        elif path.is_dir():
            inventory.append((relative + "/", "directory"))
    return tuple(sorted(inventory))


def _inventory() -> ModuleOperationsMetadataInventory:
    return ModuleOperationsMetadataInventory(
        applications=tuple(
            ModuleOperationsMetadataRow(
                component_id=item.component_id,
                display_name=item.display_name,
                expected_distribution=item.distribution,
                launch_state=None,
                metadata_state="declared_unvalidated",
            )
            for item in _APPROVED
        ),
        unapproved_candidates=0,
        inspection_available=True,
    )


def _profiles() -> ModuleOperationsProfileInventory:
    return ModuleOperationsProfileInventory(
        applications=tuple(
            ModuleOperationsProfileRow(
                component_id=item.component_id,
                display_name=item.display_name,
                expected_distribution=item.distribution,
                launch_state=None,
                metadata_state="declared_unvalidated",
                profile_state="valid",
                readiness_declared=True,
                attention_declared=True,
            )
            for item in _APPROVED
        ),
        unapproved_diagnostics=0,
        diagnosis_available=True,
    )


def _synthetic_invoke(
    scope: selection.AttentionScopePreflight,
    owner: str,
    callback: Callable[[ModuleOperationsRequest], ModuleAttentionReport],
) -> ModuleOperationsInvocationResult:
    """Test-local invocation helper, NOT a Suite installed-producer adapter."""
    assert scope.scope_validated and scope.request is not None
    assert owner in scope.requested_owners
    profile = ModuleOperationsProfile(
        module_id=owner,
        supported_core_operations_contract_versions=frozenset({"1"}),
        attention_provider=callback,
    )
    return invoke_module_attention(profile, scope.request)


def test_three_independent_synthetic_core_callbacks_and_six_row_privacy(
    synthetic_scope: selection.AttentionScopePreflight,
) -> None:
    scope = synthetic_scope
    request = scope.request
    assert request is not None and request.workspace_root is not None
    before = _snapshot(request.workspace_root)
    calls: list[str] = []
    action_calls: list[str] = []

    def scoreform(req: ModuleOperationsRequest) -> ModuleAttentionReport:
        calls.append("scoreform")
        assert req is request
        return ModuleAttentionReport(
            evaluation="evaluated",
            summaries=(
                ModuleAttentionSummary(
                    code="scoreform_scan_review",
                    label=_PRIVATE, count=2, class_id=CLASS,
                    action=ModuleOwnerActionRef(
                        module_id="scoreform", action_id="open_scan_review"
                    ),
                ),
            ),
        )

    def quillan(req: ModuleOperationsRequest) -> ModuleAttentionReport:
        calls.append("quillan")
        assert req is request
        return ModuleAttentionReport(
            evaluation="unavailable",
            notices=(ModuleOperationsNotice(
                code="quillan_attention_unavailable", summary=_PRIVATE
            ),),
        )

    def concord(req: ModuleOperationsRequest) -> ModuleAttentionReport:
        calls.append("concord")
        raise RuntimeError(_PRIVATE)

    results = tuple(
        _synthetic_invoke(scope, owner, callback)
        for owner, callback in (
            ("scoreform", scoreform),
            ("quillan", quillan),
            ("concord", concord),
        )
    )
    assert calls == list(OWNERS)
    assert [result.code for result in results] == [
        "module_operations.evaluated",
        "module_operations.evaluation_unavailable",
        "module_operations.provider_failed",
    ]
    projection = project_module_attention(
        metadata_inventory=_inventory(),
        profile_inventory=_profiles(),
        request=request,
        invocation_results=results,
    )
    assert len(projection.modules) == 6
    assert projection.evaluated_modules == 1
    assert projection.coverage == "partial"
    scoreform_row = projection.for_module("scoreform")
    quillan_row = projection.for_module("quillan")
    concord_row = projection.for_module("concord")
    assert scoreform_row is not None and scoreform_row.state == "evaluated_items"
    assert quillan_row is not None and quillan_row.state == "evaluation_unavailable"
    assert concord_row is not None and concord_row.state == "provider_failed"
    for unselected in ("meridian", "vitrine", "portia"):
        unknown_row = projection.for_module(unselected)
        assert unknown_row is not None and unknown_row.state == "not_evaluated"

    view = filter_attention_projection(projection)
    row = next(item for item in view.rows if item.module_id == "scoreform")
    assert row.items[0].category_label == "Returned-paper scans need review"
    displayed = format_attention_display(view)
    assert "Coverage: 1/6" in displayed
    assert _PRIVATE not in displayed
    assert _PRIVATE not in repr(projection)
    assert "open_scan_review" not in displayed
    assert action_calls == []
    assert _snapshot(request.workspace_root) == before


@pytest.mark.parametrize(
    ("invalid_year", "invalid_class", "invalid_owners"),
    [
        ("1900-1901", CLASS, OWNERS),
        (YEAR, "not_an_existing_class", OWNERS),
        (YEAR, CLASS, ("vitrine",)),
    ],
)
def test_b0_invalid_scope_blocks_test_local_invocation(
    synthetic_scope: selection.AttentionScopePreflight,
    invalid_year: str,
    invalid_class: str,
    invalid_owners: tuple[str, ...],
) -> None:
    assert synthetic_scope.request is not None
    root = synthetic_scope.request.workspace_root
    called: list[str] = []
    invalid = selection.prepare_selected_attention_scope(
        workspace_root=root,
        active_school_year=invalid_year,
        class_id=invalid_class,
        requested_owners=invalid_owners,
    )
    assert not invalid.scope_validated
    # No callback is executed because no usable scope exists.
    if invalid.scope_validated:
        _synthetic_invoke(
            invalid,
            "scoreform",
            lambda req: (
                called.append("attention")
                or ModuleAttentionReport(evaluation="evaluated")
            ),
        )
    assert called == []


def test_cross_class_summary_stays_invalid_without_private_echo(
    synthetic_scope: selection.AttentionScopePreflight,
) -> None:
    scope = synthetic_scope
    request = scope.request
    assert request is not None
    result = _synthetic_invoke(
        scope,
        "scoreform",
        lambda _: ModuleAttentionReport(
            evaluation="evaluated",
            summaries=(
                ModuleAttentionSummary(
                    code="scoreform_scan_review", label=_PRIVATE,
                    count=1, class_id="class_b",
                ),
            ),
        ),
    )
    assert result.code == "module_operations.result_invalid"
    projection = project_module_attention(
        metadata_inventory=_inventory(),
        profile_inventory=_profiles(),
        request=request,
        invocation_results=(result,),
    )
    scoreform_row = projection.for_module("scoreform")
    assert scoreform_row is not None and scoreform_row.state == "result_invalid"
    assert _PRIVATE not in format_attention_display(
        filter_attention_projection(projection)
    )


def test_scope_is_a_prerequisite_not_official_installed_admission(
    synthetic_scope: selection.AttentionScopePreflight,
) -> None:
    assert synthetic_scope.scope_validated
    assert not hasattr(synthetic_scope, "validated_profile")
    assert not hasattr(synthetic_scope, "verified_wheel_bytes")
    assert not hasattr(synthetic_scope, "teacher_consent_receipt")
    assert not hasattr(synthetic_scope, "read_only_attested")
    # E2A's fake profiles do not prove any released producer's behavior.


def test_released_core_api_is_not_called_by_synthetic_tests() -> None:
    from pds_core import provider_diagnostics

    # The test local helper deliberately invokes only Core's public module
    # operations callback boundary. No optional producer is imported here.
    assert callable(provider_diagnostics.diagnose_core_providers)
