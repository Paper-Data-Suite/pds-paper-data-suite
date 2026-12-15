"""E3B: synthetic consent, exact-owner, context drift, and display refusals.

Never executes an installed ScoreForm/Quillan/Concord provider or reads
an existing teacher workspace. All callbacks are local synthetic functions.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import pytest
from pds_core.class_metadata import (
    create_class_metadata,
    write_class_metadata_for_class,
)
from pds_core.classes import ensure_class_folder
from pds_core.module_operations import (
    ModuleAttentionReport,
    ModuleAttentionSummary,
    ModuleOperationsNotice,
    ModuleOperationsProfile,
    ModuleOperationsRequest,
    ModuleOwnerActionRef,
    ModuleReadinessReport,
)
from pds_core.provider_diagnostics import (
    ProviderDiagnosticResult,
    ProviderEntryPointMetadata,
)
from pds_core.school_years import open_school_year
from pds_core.workspace import ensure_workspace_root

from paper_data_suite import module_attention_selection as selection
from paper_data_suite.evergreen_local_registry import APPROVED_COMPONENTS
from paper_data_suite.module_attention_explicit_evaluation import (
    SelectedAttentionOutcome,
    evaluate_explicit_selected_attention,
)
from paper_data_suite.module_attention_installed_custody import InstalledCustody
from paper_data_suite.module_attention_label_policy import GENERIC_ATTENTION_LABEL
from paper_data_suite.module_attention_rendering import format_attention_display
from paper_data_suite.module_operations_inventory import (
    ModuleOperationsMetadataInventory,
    ModuleOperationsMetadataRow,
)

YEAR = "2026-2027"
CLASS = "class_a"
OWNERS = ("scoreform", "quillan", "concord")
PRIVATE = "PRIVATE_STUDENT_ID_DO_NOT_DISPLAY"
APPROVED = tuple(item for item in APPROVED_COMPONENTS if item.launchable)


@pytest.fixture
def synthetic_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> Path:
    root = tmp_path / "fictional_teacher_workspace"
    ensure_workspace_root(root)
    open_school_year(root, YEAR, opened_at=datetime(2026, 9, 8, tzinfo=timezone.utc))
    ensure_class_folder(root, CLASS)
    write_class_metadata_for_class(root, create_class_metadata(
        CLASS, YEAR, created_at=datetime(2026, 9, 8, tzinfo=timezone.utc),
    ))
    (root / "fictional_canary.txt").write_bytes(b"SYNTHETIC_NO_STUDENT_DATA")
    monkeypatch.setattr(selection, "resolve_workspace_root", lambda: root)
    return root


def _snapshot(root: Path) -> tuple[tuple[str, str], ...]:
    rows: list[tuple[str, str]] = []
    for item in root.rglob("*"):
        relative = item.relative_to(root).as_posix()
        if item.is_file():
            rows.append((relative, hashlib.sha256(item.read_bytes()).hexdigest()))
        elif item.is_dir():
            rows.append((relative + "/", "directory"))
    return tuple(sorted(rows))


def _metadata() -> ModuleOperationsMetadataInventory:
    return ModuleOperationsMetadataInventory(
        applications=tuple(
            ModuleOperationsMetadataRow(
                component_id=item.component_id,
                display_name=item.display_name,
                expected_distribution=item.distribution,
                launch_state=None,
                metadata_state="declared_unvalidated",
            )
            for item in APPROVED
        ),
        unapproved_candidates=0,
        inspection_available=True,
    )


def _custody(_wheelhouse: Path, owner: str) -> InstalledCustody:
    return InstalledCustody("installed_payload_matched", ("core", owner))


def _report(
    owner: str, request: ModuleOperationsRequest,
) -> ModuleAttentionReport:
    assert request.active_school_year == YEAR
    assert request.class_id == CLASS
    return ModuleAttentionReport(
        evaluation="evaluated",
        summaries=(
            ModuleAttentionSummary(
                code="unreviewed_private_category",
                label=PRIVATE,
                count=2,
                class_id=CLASS,
                action=ModuleOwnerActionRef(
                    module_id=owner, action_id="never_execute"
                ),
            ),
        ),
    )


def _diag(
    owner: str, distribution: str,
    *,
    callback: Callable[
        [ModuleOperationsRequest], ModuleAttentionReport
    ] | None = None,
) -> ProviderDiagnosticResult:
    profile = ModuleOperationsProfile(
        module_id=owner,
        supported_core_operations_contract_versions=frozenset({"1"}),
        attention_provider=callback or (
            lambda request: _report(owner, request)
        ),
    )
    return ProviderDiagnosticResult(
        metadata=ProviderEntryPointMetadata(
            provider_kind="module_operations",
            entry_point_group="paper_data_suite.module_operations",
            entry_point_name=owner,
            entry_point_target="synthetic:factory",
            distribution_name=distribution,
        ),
        stage="valid",
        code="provider.valid",
        message="Synthetic success",
        load_attempted=True,
        load_succeeded=True,
        provider_call_attempted=True,
        provider_call_succeeded=True,
        declared_identity=owner,
        profile_validation="passed",
        core_compatibility="passed",
        registry_conflict=False,
        validated_profile=profile,
    )


def _run(
    root: Path,
    *,
    teacher_confirmed: bool = True,
    include_dashboard: bool = False,
    owners: tuple[str, ...] = OWNERS,
    custody: Callable[[Path, str], InstalledCustody] = _custody,
    diagnose: Callable[[str, str], ProviderDiagnosticResult] = _diag,
    metadata: Callable[[], ModuleOperationsMetadataInventory] = _metadata,
) -> SelectedAttentionOutcome:
    return evaluate_explicit_selected_attention(
        teacher_confirmed=teacher_confirmed,
        include_dashboard=include_dashboard,
        wheelhouse=root.parent / "not_used_with_injected_custody",
        workspace_root=root,
        active_school_year=YEAR,
        class_id=CLASS,
        requested_owners=owners,
        metadata_reader=metadata,
        custody_reader=custody,
        diagnose=diagnose,
    )


def test_permission_off_fails_before_custody_metadata_and_callbacks(
    synthetic_root: Path,
) -> None:
    calls: list[str] = []

    def forbidden_custody(path: Path, owner: str) -> InstalledCustody:
        calls.append("custody")
        raise AssertionError("should not inspect installed code")

    def forbidden_metadata() -> ModuleOperationsMetadataInventory:
        calls.append("metadata")
        raise AssertionError("should not inspect provider metadata")

    result = _run(
        synthetic_root, teacher_confirmed=False,
        custody=forbidden_custody, metadata=forbidden_metadata,
    )
    assert result.code == "approval_required"
    assert result.display is None
    assert calls == []


@pytest.mark.parametrize(
    "owners",
    [(), ("vitrine",), ("scoreform", "scoreform"), ("portia", "meridian")],
)
def test_invalid_owner_selection_refuses_before_loading(
    synthetic_root: Path, owners: tuple[str, ...],
) -> None:
    calls: list[str] = []

    def forbidden(owner: str, distribution: str) -> ProviderDiagnosticResult:
        calls.append(owner)
        return _diag(owner, distribution)

    result = _run(synthetic_root, owners=owners, diagnose=forbidden)
    assert result.code == "scope_refused"
    assert calls == []


def test_three_selected_synthetic_callbacks_do_not_write_or_leak(
    synthetic_root: Path,
) -> None:
    before = _snapshot(synthetic_root)
    called: list[str] = []
    approved_wheels: list[str] = []

    def custody(path: Path, owner: str) -> InstalledCustody:
        approved_wheels.append(owner)
        return _custody(path, owner)

    def diagnose(owner: str, distribution: str) -> ProviderDiagnosticResult:
        called.append(owner)
        return _diag(owner, distribution)

    result = _run(synthetic_root, custody=custody, diagnose=diagnose)
    assert result.code == "selected_evaluated"
    assert result.fully_evaluated
    assert called == list(OWNERS)
    assert approved_wheels == [
        "scoreform", "scoreform", "quillan", "quillan",
        "concord", "concord",
    ]
    assert result.display is not None
    assert len(result.display.rows) == 6
    assert result.display.coverage == "partial"
    assert result.display.evaluated_modules == 3
    safe = format_attention_display(result.display)
    assert "Coverage: 3/6" in safe
    assert PRIVATE not in safe
    assert PRIVATE not in repr(result)
    assert "never_execute" not in safe
    for owner in OWNERS:
        row = next(row for row in result.display.rows if row.module_id == owner)
        assert row.items[0].category_label == GENERIC_ATTENTION_LABEL
    assert _snapshot(synthetic_root) == before


def test_owner_custody_failure_isolated_from_other_owners(
    synthetic_root: Path,
) -> None:
    calls: list[str] = []

    def custody(path: Path, owner: str) -> InstalledCustody:
        if owner == "quillan":
            return InstalledCustody("installed_payload_mismatch", ("core", owner))
        return _custody(path, owner)

    def diagnose(owner: str, distribution: str) -> ProviderDiagnosticResult:
        calls.append(owner)
        return _diag(owner, distribution)

    result = _run(synthetic_root, custody=custody, diagnose=diagnose)
    assert result.code == "selected_partial"
    assert [(item.owner, item.code) for item in result.owners] == [
        ("scoreform", "evaluated"),
        ("quillan", "custody_unqualified"),
        ("concord", "evaluated"),
    ]
    assert calls == ["scoreform", "concord"]
    assert result.display is not None
    assert result.display.evaluated_modules == 2


def test_valid_but_wrong_profile_owner_is_rejected(
    synthetic_root: Path,
) -> None:
    def wrong(owner: str, distribution: str) -> ProviderDiagnosticResult:
        return _diag("concord" if owner == "scoreform" else owner, distribution)

    result = _run(synthetic_root, owners=("scoreform",), diagnose=wrong)
    assert result.code == "selected_partial"
    assert result.owners[0].code == "diagnosis_unqualified"
    assert result.display is not None
    assert result.display.evaluated_modules == 0


def test_partial_notice_cannot_become_zero_attention(
    synthetic_root: Path,
) -> None:
    def partial(owner: str, distribution: str) -> ProviderDiagnosticResult:
        return _diag(
            owner, distribution,
            callback=lambda req: ModuleAttentionReport(
                evaluation="evaluated",
                notices=(ModuleOperationsNotice(
                    code="partial_source", summary=PRIVATE
                ),),
            ),
        )

    result = _run(synthetic_root, owners=("scoreform",), diagnose=partial)
    assert result.owners[0].code == "evaluated_partial"
    assert result.code == "selected_partial"
    assert result.display is not None
    assert result.display.evaluated_modules == 0
    assert result.display.rows[0].state == "evaluated_partial"
    safe = format_attention_display(result.display)
    assert "not an all-clear" in safe
    assert PRIVATE not in safe


def test_partial_owner_keeps_known_positive_items_but_not_clearance(
    synthetic_root: Path,
) -> None:
    def partial(owner: str, distribution: str) -> ProviderDiagnosticResult:
        def callback(req: ModuleOperationsRequest) -> ModuleAttentionReport:
            report = _report(owner, req)
            return ModuleAttentionReport(
                evaluation="evaluated",
                summaries=report.summaries,
                notices=(ModuleOperationsNotice(
                    code="partial_source", summary=PRIVATE,
                ),),
            )

        return _diag(owner, distribution, callback=callback)

    result = _run(
        synthetic_root, owners=("scoreform",), diagnose=partial,
    )
    assert result.code == "selected_partial"
    assert result.owners[0].code == "evaluated_partial"
    assert result.display is not None
    assert result.display.evaluated_modules == 0
    assert result.display.coverage == "none_evaluated"
    scoreform = result.display.rows[0]
    assert scoreform.state == "evaluated_partial"
    assert scoreform.reported_items == 1
    assert scoreform.items[0].owner_count == 2
    safe = format_attention_display(result.display)
    assert "Incomplete evaluation" in safe
    assert "owner count: 2" in safe
    assert "INCOMPLETE: uninspected sources" in safe
    assert PRIVATE not in safe
    assert "unreviewed_private_category" not in safe
    assert "never_execute" not in safe


def test_bad_native_callback_fails_only_its_owner(
    synthetic_root: Path,
) -> None:
    def diagnose(owner: str, distribution: str) -> ProviderDiagnosticResult:
        if owner != "quillan":
            return _diag(owner, distribution)

        def raise_private(request: ModuleOperationsRequest) -> ModuleAttentionReport:
            raise RuntimeError(PRIVATE)

        return _diag(owner, distribution, callback=raise_private)

    result = _run(synthetic_root, diagnose=diagnose)
    assert result.owners[1].code == "provider_failed"
    assert result.owners[0].code == "evaluated"
    assert result.owners[2].code == "evaluated"
    assert result.display is not None
    assert result.display.evaluated_modules == 2
    assert PRIVATE not in repr(result)
    assert PRIVATE not in format_attention_display(result.display)


def test_selection_changes_during_profile_factory_refuses_invocation(
    synthetic_root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    called: list[str] = []
    selected = [synthetic_root]

    def diagnose(owner: str, distribution: str) -> ProviderDiagnosticResult:
        selected[0] = synthetic_root.parent / "unapproved"
        called.append("profile")
        return _diag(owner, distribution)

    monkeypatch.setattr(
        selection, "resolve_workspace_root", lambda: selected[0]
    )
    result = _run(
        synthetic_root, owners=("scoreform",), diagnose=diagnose
    )
    assert called == ["profile"]
    assert result.owners[0].code == "scope_changed"
    assert result.display is not None
    assert result.display.evaluated_modules == 0


def test_selection_change_after_callback_discards_report(
    synthetic_root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    selected = [synthetic_root]
    monkeypatch.setattr(
        selection, "resolve_workspace_root", lambda: selected[0]
    )

    def callback(request: ModuleOperationsRequest) -> ModuleAttentionReport:
        selected[0] = synthetic_root.parent / "other"
        return _report("scoreform", request)

    def diagnose(owner: str, distribution: str) -> ProviderDiagnosticResult:
        return _diag(owner, distribution, callback=callback)

    result = _run(
        synthetic_root, owners=("scoreform",), diagnose=diagnose
    )
    assert result.owners[0].code == "scope_changed"
    assert result.display is not None
    assert result.display.evaluated_modules == 0


def test_foreign_custody_identity_prevents_factory_loading(
    synthetic_root: Path,
) -> None:
    calls: list[str] = []

    def wrong(path: Path, owner: str) -> InstalledCustody:
        return InstalledCustody("installed_payload_matched", ("core", "foreign"))

    def diagnose(owner: str, distribution: str) -> ProviderDiagnosticResult:
        calls.append(owner)
        return _diag(owner, distribution)

    result = _run(
        synthetic_root, owners=("scoreform",),
        custody=wrong, diagnose=diagnose,
    )
    assert result.owners[0].code == "custody_unqualified"
    assert calls == []


def test_classless_scope_refused_even_with_true_boolean(
    synthetic_root: Path,
) -> None:
    result = evaluate_explicit_selected_attention(
        teacher_confirmed=True,
        wheelhouse=synthetic_root.parent,
        workspace_root=synthetic_root,
        active_school_year=YEAR,
        class_id=None,
        requested_owners=("scoreform",),
        custody_reader=_custody,
        diagnose=_diag,
        metadata_reader=_metadata,
    )
    assert result.code == "scope_refused"
    assert result.display is None


def test_no_attention_capability_refuses_without_call(
    synthetic_root: Path,
) -> None:
    calls: list[str] = []

    def readiness(request: ModuleOperationsRequest) -> ModuleReadinessReport:
        calls.append("readiness")
        return ModuleReadinessReport(evaluation="evaluated", ready=True)

    def no_attention(
        owner: str, distribution: str
    ) -> ProviderDiagnosticResult:
        return replace(
            _diag(owner, distribution),
            validated_profile=ModuleOperationsProfile(
                module_id=owner,
                supported_core_operations_contract_versions=frozenset({"1"}),
                readiness_provider=readiness,
                attention_provider=None,
            ),
        )

    result = _run(
        synthetic_root, owners=("scoreform",), diagnose=no_attention
    )
    assert result.code == "selected_partial"
    assert result.owners[0].code == "capability_absent"
    assert calls == []


def test_unavailable_metadata_never_invokes_any_owner(
    synthetic_root: Path,
) -> None:
    def unavailable() -> ModuleOperationsMetadataInventory:
        raise RuntimeError(PRIVATE)

    result = _run(synthetic_root, metadata=unavailable)
    assert result.code == "metadata_unavailable"
    assert result.display is None
    assert PRIVATE not in repr(result)


def test_cross_class_report_is_invalid_not_accepted(
    synthetic_root: Path,
) -> None:
    def cross_class(owner: str, distribution: str) -> ProviderDiagnosticResult:
        return _diag(
            owner, distribution,
            callback=lambda _: ModuleAttentionReport(
                evaluation="evaluated",
                summaries=(ModuleAttentionSummary(
                    code="unreviewed_private_category",
                    label=PRIVATE, count=1, class_id="class_b"
                ),),
            ),
        )

    result = _run(
        synthetic_root, owners=("scoreform",), diagnose=cross_class,
    )
    assert result.owners[0].code == "result_invalid"
    assert result.code == "selected_partial"
    assert result.display is not None
    assert result.display.evaluated_modules == 0


def test_no_startup_import_or_broad_diagnosis_in_selected_seam() -> None:
    import inspect

    from paper_data_suite import module_attention_explicit_evaluation as seam

    body = inspect.getsource(seam._public_exact_diagnosis)
    assert "diagnose_selected_core_provider" in body
    assert "diagnose_core_providers(" not in body
    evaluator = inspect.getsource(seam.evaluate_explicit_selected_attention)
    assert "invoke_module_readiness" not in evaluator
    assert "owner_action" not in evaluator


def test_issue22_five_callbacks_exact_consent_and_privacy(
    synthetic_root: Path,
) -> None:
    owners = (*OWNERS, "meridian", "portia")
    factories: list[str] = []
    callbacks: list[str] = []
    before = _snapshot(synthetic_root)

    def diagnose(owner: str, distribution: str) -> ProviderDiagnosticResult:
        factories.append(owner)

        def callback(request: ModuleOperationsRequest) -> ModuleAttentionReport:
            callbacks.append(owner)
            return _report(owner, request)

        return _diag(owner, distribution, callback=callback)

    result = _run(synthetic_root, owners=owners, diagnose=diagnose)
    assert result.fully_evaluated
    assert factories == callbacks == list(owners)
    assert result.display is not None
    assert result.display.evaluated_modules == 5
    assert result.display.coverage == "partial"
    text = format_attention_display(result.display)
    assert "Coverage: 5/6" in text
    assert "Vitrine: Attention not evaluated" in text
    assert PRIVATE not in text and "never_execute" not in text
    assert _snapshot(synthetic_root) == before


def test_issue22_selected_failure_is_not_unselected(
    synthetic_root: Path,
) -> None:
    def custody(path: Path, owner: str) -> InstalledCustody:
        if owner == "portia":
            return InstalledCustody("wheel_invalid", ("core", owner))
        return _custody(path, owner)

    result = _run(
        synthetic_root, owners=("meridian", "portia"), custody=custody,
    )
    assert result.code == "selected_partial"
    assert result.display is not None
    rows = {row.module_id: row for row in result.display.rows}
    assert rows["meridian"].state == "evaluated_items"
    assert rows["portia"].state == "profile_unqualified"
    assert rows["vitrine"].state == "not_evaluated"
    assert rows["scoreform"].state == "not_evaluated"
    assert result.display.evaluated_modules == 1


def test_dashboard_opt_in_preserves_legacy_and_minimizes_data(
    synthetic_root: Path,
) -> None:
    legacy = _run(synthetic_root, owners=("scoreform",))
    assert legacy.dashboard is None
    calls: list[str] = []

    def diagnose(owner: str, distribution: str) -> ProviderDiagnosticResult:
        calls.append(owner)
        return _diag(owner, distribution)

    result = _run(
        synthetic_root, owners=("scoreform",), include_dashboard=True,
        diagnose=diagnose,
    )
    assert result.display == legacy.display
    assert calls == ["scoreform"]
    assert result.dashboard is not None
    assert result.dashboard.evaluated_count == 1
    assert result.dashboard.selected_count == 1
    assert result.dashboard.rows[0].items[0].label == GENERIC_ATTENTION_LABEL
    assert "unreviewed_private_category" not in repr(result.dashboard)
    assert "never_execute" not in repr(result.dashboard)
    assert PRIVATE not in repr(result.dashboard)
    assert _run(
        synthetic_root, teacher_confirmed=False, include_dashboard=True,
    ).dashboard is None


def test_dashboard_opt_in_refuses_context_changed_after_callback(
    synthetic_root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    selected = [synthetic_root]
    monkeypatch.setattr(
        selection, "resolve_workspace_root", lambda: selected[0],
    )

    def diagnose(owner: str, distribution: str) -> ProviderDiagnosticResult:
        def callback(request: ModuleOperationsRequest) -> ModuleAttentionReport:
            selected[0] = synthetic_root.parent / "fictional_other_root"
            return _report(owner, request)

        return _diag(owner, distribution, callback=callback)

    result = _run(
        synthetic_root, owners=("scoreform",), include_dashboard=True,
        diagnose=diagnose,
    )
    assert result.code == "scope_refused"
    assert result.dashboard is None
    assert result.display is None
    assert result.owners[0].code == "scope_changed"


def test_foreign_year_refused_before_provider_discovery(synthetic_root: Path) -> None:
    write_class_metadata_for_class(synthetic_root, create_class_metadata(
        CLASS, "2025-2026",
        created_at=datetime(2025, 9, 8, tzinfo=timezone.utc),
    ), overwrite=True)
    before = _snapshot(synthetic_root)
    calls: list[str] = []

    def metadata() -> ModuleOperationsMetadataInventory:
        calls.append("metadata")
        return _metadata()

    result = _run(synthetic_root, include_dashboard=True, metadata=metadata)
    assert result.code == "scope_refused"
    assert result.dashboard is None and result.display is None
    assert calls == []
    assert _snapshot(synthetic_root) == before


def test_class_year_change_during_callback_discards_dashboard(
    synthetic_root: Path,
) -> None:
    def diagnose(owner: str, distribution: str) -> ProviderDiagnosticResult:
        def callback(request: ModuleOperationsRequest) -> ModuleAttentionReport:
            write_class_metadata_for_class(synthetic_root, create_class_metadata(
                CLASS, "2025-2026",
                created_at=datetime(2025, 9, 8, tzinfo=timezone.utc),
            ), overwrite=True)
            return _report(owner, request)

        return _diag(owner, distribution, callback=callback)

    result = _run(
        synthetic_root, owners=("scoreform",), include_dashboard=True,
        diagnose=diagnose,
    )
    assert result.code == "scope_refused"
    assert result.dashboard is None and result.display is None
    assert result.owners[0].code == "scope_changed"


@pytest.mark.parametrize("custody_call", [1, 2])
def test_class_year_change_during_custody_refuses_next_owner_boundary(
    synthetic_root: Path, custody_call: int,
) -> None:
    checked: list[str] = []
    diagnosed: list[str] = []
    invoked: list[str] = []

    def custody(path: Path, owner: str) -> InstalledCustody:
        checked.append(owner)
        if len(checked) == custody_call:
            write_class_metadata_for_class(synthetic_root, create_class_metadata(
                CLASS, "2025-2026",
                created_at=datetime(2025, 9, 8, tzinfo=timezone.utc),
            ), overwrite=True)
        return _custody(path, owner)

    def diagnose(owner: str, distribution: str) -> ProviderDiagnosticResult:
        diagnosed.append(owner)

        def callback(request: ModuleOperationsRequest) -> ModuleAttentionReport:
            invoked.append(owner)
            return _report(owner, request)

        return _diag(owner, distribution, callback=callback)

    result = _run(
        synthetic_root, owners=("scoreform",), include_dashboard=True,
        custody=custody, diagnose=diagnose,
    )
    assert len(checked) == custody_call
    assert diagnosed == ([] if custody_call == 1 else ["scoreform"])
    assert invoked == []
    assert result.code == "scope_refused" and result.dashboard is None
    assert result.owners[0].code == "scope_changed"
