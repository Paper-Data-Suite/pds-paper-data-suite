"""Suite #21 E3B: opt-in selected-owner attention evaluation, never startup.

The caller is responsible for obtaining actual teacher consent; a Boolean is
a deliberate invocation guard, NOT authenticated identity or a consent receipt.
No CLI/Teacher Home hook imports or invokes this module by default. Exact
installed Core/producer source payload custody and fresh B0 workspace checks
must pass before every public Core selected factory and attention callback.
No owner action or readiness is ever dispatched.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from importlib import import_module
from pathlib import Path
from typing import Literal, cast

from pds_core.module_operations import (
    ModuleAttentionReport,
    ModuleOperationsInvocationResult,
    ModuleOperationsProfile,
    ModuleOperationsRequest,
    invoke_module_attention,
    validate_module_operations_invocation_result,
)
from pds_core.provider_diagnostics import ProviderDiagnosticResult

from paper_data_suite.evergreen_local_registry import APPROVED_COMPONENTS
from paper_data_suite.module_attention_dashboard import (
    DashboardObservation,
    DashboardScope,
    build_dashboard_observation,
)
from paper_data_suite.module_attention_installed_custody import (
    InstalledCustody,
    inspect_installed_owner,
)
from paper_data_suite.module_attention_owner_policy import CLASS_ATTENTION_OWNERS
from paper_data_suite.module_attention_projection import project_module_attention
from paper_data_suite.module_attention_rendering import (
    AttentionDisplay,
    filter_attention_projection,
)
from paper_data_suite.module_attention_selection import (
    AttentionScopePreflight,
    prepare_selected_attention_scope,
)
from paper_data_suite.module_operations_diagnosis import (
    ModuleOperationsProfileInventory,
    ModuleOperationsProfileRow,
    _safe_diagnostic,
)
from paper_data_suite.module_operations_inventory import (
    ModuleOperationsMetadataInventory,
    ModuleOperationsMetadataRow,
    collect_module_operations_metadata,
)

_APPROVED = tuple(item for item in APPROVED_COMPONENTS if item.launchable)
_DISTRIBUTIONS = {
    item.component_id: item.distribution for item in _APPROVED
}
OutcomeCode = Literal[
    "approval_required", "scope_refused", "metadata_unavailable",
    "selected_evaluated", "selected_partial",
]
OwnerCode = Literal[
    "metadata_unqualified", "custody_unqualified", "diagnosis_unqualified",
    "capability_absent", "scope_changed", "provider_failed",
    "result_invalid", "evaluation_unavailable", "evaluated_partial",
    "evaluated",
]
ScopeReader = Callable[..., AttentionScopePreflight]
CustodyReader = Callable[[Path, str], InstalledCustody]
DiagnosticReader = Callable[[str, str], ProviderDiagnosticResult]
InvocationReader = Callable[
    [ModuleOperationsProfile, ModuleOperationsRequest],
    ModuleOperationsInvocationResult,
]
MetadataReader = Callable[[], ModuleOperationsMetadataInventory]


@dataclass(frozen=True, slots=True)
class OwnerOutcome:
    """One fixed owner ID and bounded state, never a raw provider report."""

    owner: str
    code: OwnerCode


@dataclass(frozen=True, slots=True)
class SelectedAttentionOutcome:
    """Safe legacy display and optional minimized dashboard observation."""

    code: OutcomeCode
    owners: tuple[OwnerOutcome, ...] = ()
    display: AttentionDisplay | None = field(default=None, repr=False)
    dashboard: DashboardObservation | None = field(default=None, repr=False)

    @property
    def fully_evaluated(self) -> bool:
        return self.code == "selected_evaluated"


def _public_exact_diagnosis(
    owner: str, distribution: str
) -> ProviderDiagnosticResult:
    """Load only Core's public selected selector, never broad diagnosis."""
    module = import_module("pds_core.provider_diagnostics")
    selected = getattr(module, "diagnose_selected_core_provider")
    return cast(
        ProviderDiagnosticResult,
        selected(
            provider_kind="module_operations",
            entry_point_name=owner,
            expected_distribution=distribution,
        ),
    )


def _fresh_scope(
    root: Path, year: str, class_id: str | None,
    owners: tuple[str, ...], reader: ScopeReader,
) -> AttentionScopePreflight | None:
    try:
        observation = reader(
            workspace_root=root, active_school_year=year,
            class_id=class_id, requested_owners=owners,
        )
        if (
            not isinstance(observation, AttentionScopePreflight)
            or not observation.scope_validated
            or observation.request is None
            or observation.request.workspace_root != root
            or observation.request.active_school_year != year
            or observation.request.class_id != class_id
            or observation.requested_owners != owners
        ):
            return None
        return observation
    except Exception:
        return None


def _qualified_metadata(
    inventory: ModuleOperationsMetadataInventory,
) -> bool:
    try:
        if (
            not isinstance(inventory, ModuleOperationsMetadataInventory)
            or inventory.inspection_available is not True
            or len(inventory.applications) != len(_APPROVED)
        ):
            return False
        return all(
            isinstance(row, ModuleOperationsMetadataRow)
            and row.component_id == approved.component_id
            and row.expected_distribution == approved.distribution
            and row.display_name == approved.display_name
            for row, approved in zip(
                inventory.applications, _APPROVED, strict=True
            )
        )
    except Exception:
        return False


def _qualified_profile(
    result: ProviderDiagnosticResult, owner: str,
) -> ModuleOperationsProfile | None:
    if not isinstance(result, ProviderDiagnosticResult):
        return None
    status, _, attention = _safe_diagnostic(
        result, component_id=owner, distribution=_DISTRIBUTIONS[owner]
    )
    if status != "valid" or type(attention) is not bool:
        return None
    profile = result.validated_profile
    return profile if isinstance(profile, ModuleOperationsProfile) else None


def _qualified_custody(
    wheelhouse: Path, owner: str, reader: CustodyReader,
) -> bool:
    try:
        observed = reader(wheelhouse, owner)
        return (
            isinstance(observed, InstalledCustody)
            and observed.payload_matched
            and observed.examined == ("core", owner)
        )
    except Exception:
        return False


def _invoke_selected(
    profile: ModuleOperationsProfile,
    request: ModuleOperationsRequest,
    owner: str,
    reader: InvocationReader,
) -> tuple[OwnerCode, ModuleOperationsInvocationResult | None]:
    try:
        outcome = reader(profile, request)
        if (
            not isinstance(outcome, ModuleOperationsInvocationResult)
            or outcome.module_id != owner
            or outcome.capability != "attention"
        ):
            return "result_invalid", None
        validate_module_operations_invocation_result(outcome)
        if outcome.code == "module_operations.provider_failed":
            return "provider_failed", outcome
        if outcome.code == "module_operations.result_invalid":
            return "result_invalid", outcome
        if outcome.code == "module_operations.evaluation_unavailable":
            return "evaluation_unavailable", outcome
        if outcome.code != "module_operations.evaluated":
            return "result_invalid", None
        report = outcome.report
        if not isinstance(report, ModuleAttentionReport):
            return "result_invalid", None
        if report.notices:
            # Preserve Core-validated positive findings for the privacy-safe
            # projection, but never mark this owner fully evaluated.
            return "evaluated_partial", outcome
        return "evaluated", outcome
    except Exception:
        return "provider_failed", None


def evaluate_explicit_selected_attention(
    *,
    teacher_confirmed: bool = False,
    wheelhouse: Path,
    workspace_root: Path,
    active_school_year: str,
    class_id: str | None,
    requested_owners: tuple[str, ...],
    include_dashboard: bool = False,
    scope_reader: ScopeReader = prepare_selected_attention_scope,
    custody_reader: CustodyReader = inspect_installed_owner,
    diagnose: DiagnosticReader = _public_exact_diagnosis,
    invoke: InvocationReader = invoke_module_attention,
    metadata_reader: MetadataReader = collect_module_operations_metadata,
) -> SelectedAttentionOutcome:
    """Execute only exact independently selected installed owners on demand.

    Not a user-login authority boundary, OS sandbox or read-only guarantee.
    A future approved UI must obtain a fresh explicit user action per call.
    """
    if teacher_confirmed is not True:
        return SelectedAttentionOutcome("approval_required")
    if type(include_dashboard) is not bool:
        return SelectedAttentionOutcome("scope_refused")
    # School-wide/classless execution requires separate privacy acceptance.
    if type(class_id) is not str or not class_id:
        return SelectedAttentionOutcome("scope_refused")
    if (
        type(requested_owners) is not tuple
        or not requested_owners
        or any(
            type(owner) is not str or owner not in CLASS_ATTENTION_OWNERS
            for owner in requested_owners
        )
        or len(requested_owners) != len(set(requested_owners))
        or requested_owners != tuple(
            owner for owner in CLASS_ATTENTION_OWNERS if owner in requested_owners
        )
    ):
        return SelectedAttentionOutcome("scope_refused")
    scope = _fresh_scope(
        workspace_root, active_school_year, class_id,
        requested_owners, scope_reader,
    )
    if scope is None or scope.request is None:
        return SelectedAttentionOutcome("scope_refused")
    try:
        inventory = metadata_reader()
    except Exception:
        return SelectedAttentionOutcome("metadata_unavailable")
    if not _qualified_metadata(inventory):
        return SelectedAttentionOutcome("metadata_unavailable")

    profile_states: dict[str, ModuleOperationsProfileRow] = {}
    invocations: list[ModuleOperationsInvocationResult] = []
    owner_states: list[OwnerOutcome] = []
    for owner in requested_owners:
        # Never allow a stale B0 scope to carry between independently
        # selected owners or survive an entrypoint factory call.
        latest = _fresh_scope(
            workspace_root, active_school_year, class_id,
            requested_owners, scope_reader,
        )
        meta = inventory.for_component(owner)
        state: OwnerCode = "metadata_unqualified"
        profile: ModuleOperationsProfile | None = None
        if latest is None:
            state = "scope_changed"
        elif (
            meta is None
            or meta.metadata_state != "declared_unvalidated"
            or meta.expected_distribution != _DISTRIBUTIONS[owner]
        ):
            state = "metadata_unqualified"
        elif not _qualified_custody(wheelhouse, owner, custody_reader):
            state = "custody_unqualified"
        elif _fresh_scope(
            workspace_root, active_school_year, class_id,
            requested_owners, scope_reader,
        ) is None:
            state = "scope_changed"
        else:
            try:
                profile = _qualified_profile(
                    diagnose(owner, _DISTRIBUTIONS[owner]), owner
                )
            except Exception:
                profile = None
            if profile is None:
                state = "diagnosis_unqualified"
            elif profile.attention_provider is None:
                state = "capability_absent"
            else:
                # Revalidate current selection AND installed bytes directly
                # before the genuine public Core attention callback.
                before = _fresh_scope(
                    workspace_root, active_school_year, class_id,
                    requested_owners, scope_reader,
                )
                if before is None or before.request is None:
                    state = "scope_changed"
                elif not _qualified_custody(
                    wheelhouse, owner, custody_reader
                ):
                    state = "custody_unqualified"
                elif _fresh_scope(
                    workspace_root, active_school_year, class_id,
                    requested_owners, scope_reader,
                ) is None:
                    state = "scope_changed"
                else:
                    state, invocation = _invoke_selected(
                        profile, before.request, owner, invoke
                    )
                    # If callback changed the current Core selection or
                    # workspace/year/class, its report cannot be trusted.
                    after = _fresh_scope(
                        workspace_root, active_school_year, class_id,
                        requested_owners, scope_reader,
                    )
                    if after is None:
                        state = "scope_changed"
                    elif invocation is not None:
                        invocations.append(invocation)
        if profile is not None:
            attention = profile.attention_provider is not None
        else:
            attention = None
        profile_states[owner] = ModuleOperationsProfileRow(
            component_id=owner,
            display_name=meta.display_name if meta is not None else owner,
            expected_distribution=_DISTRIBUTIONS[owner],
            launch_state=None,
            metadata_state=meta.metadata_state if meta is not None
            else "not_declared",
            profile_state="valid" if profile is not None
            else "diagnosis_unavailable",
            readiness_declared=None,
            attention_declared=attention,
        )
        owner_states.append(OwnerOutcome(owner=owner, code=state))

    profile_inventory = ModuleOperationsProfileInventory(
        applications=tuple(
            profile_states.get(row.component_id) or
            ModuleOperationsProfileRow(
                component_id=row.component_id,
                display_name=row.display_name,
                expected_distribution=row.expected_distribution,
                launch_state=row.launch_state,
                metadata_state=row.metadata_state,
                profile_state="not_declared"
                if row.metadata_state == "not_declared"
                else "diagnosis_missing",
            )
            for row in inventory.applications
        ),
        unapproved_diagnostics=0,
        diagnosis_available=True,
    )
    try:
        projection = project_module_attention(
            metadata_inventory=inventory, profile_inventory=profile_inventory,
            request=scope.request, invocation_results=tuple(invocations),
        )
        # Unselected declared providers were deliberately not diagnosed.
        projection = replace(
            projection,
            modules=tuple(
                replace(row, state="not_evaluated")
                if row.module_id not in requested_owners
                and row.metadata_state == "declared_unvalidated"
                and row.profile_state == "diagnosis_missing"
                and row.state == "profile_unqualified"
                else row
                for row in projection.modules
            ),
        )
        display = filter_attention_projection(projection)
    except Exception:
        return SelectedAttentionOutcome(
            "metadata_unavailable", tuple(owner_states)
        )
    complete = all(row.code == "evaluated" for row in owner_states)
    dashboard = None
    if include_dashboard:
        # A final read-only scope check is specific to the opt-in dashboard.
        # Never attach a session to a stale or unverifiable context.
        final_scope = _fresh_scope(
            workspace_root, active_school_year, class_id,
            requested_owners, scope_reader,
        )
        if final_scope is None or any(
            row.code == "scope_changed" for row in owner_states
        ):
            return SelectedAttentionOutcome("scope_refused", tuple(owner_states))
        try:
            dashboard = build_dashboard_observation(
                scope=DashboardScope(
                    workspace_root, active_school_year, class_id, requested_owners,
                ),
                projection=projection,
                owner_states=tuple((row.owner, row.code) for row in owner_states),
                observed_at=datetime.now(timezone.utc),
            )
        except Exception:
            return SelectedAttentionOutcome("metadata_unavailable", tuple(owner_states))
        complete = dashboard.evaluated_count == dashboard.selected_count
    return SelectedAttentionOutcome(
        "selected_evaluated" if complete else "selected_partial",
        tuple(owner_states), display, dashboard,
    )
