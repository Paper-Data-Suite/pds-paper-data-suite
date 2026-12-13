"""Issue #23 C1: release-reviewed, non-executable manual guidance.

The exact owner/category/action pair selects a fixed sentence. No raw owner
reference, category code, work ID, path or callable survives this boundary.
See docs/integration/issue23-attention-dashboard.md, A3.
"""

from __future__ import annotations

from typing import Final

from pds_core.module_operations import ModuleOwnerActionRef

from paper_data_suite.module_attention_label_policy import label_for_attention_category

# Owner, inert action ID, fixed guidance, exact category suffixes.
_GROUPS: Final[tuple[tuple[str, str, str, tuple[str, ...]], ...]] = (
    (
        "scoreform", "open_scan_review",
        "Review returned-paper scans and incomplete attempts in ScoreForm.",
        (
            "incomplete_attempt",
            "scan_review",
        ),
    ),
    (
        "scoreform", "open_share_results",
        "Inspect Results sharing in ScoreForm.",
        (
            "results_registration_pending",
            "results_manifest_pending",
            "results_publication_pending",
            "results_supersession_pending",
            "results_publication_recovery",
            "results_state_attention",
        ),
    ),
    (
        "quillan", "open_scan_review",
        "Inspect returned-paper scan review in Quillan.",
        (
            "scan_review",
        ),
    ),
    (
        "quillan", "open_post_dispatch_review",
        "Inspect post-dispatch recovery in Quillan.",
        (
            "post_dispatch_review",
        ),
    ),
    (
        "quillan", "open_review_queue",
        "Inspect the assignment review queue in Quillan.",
        (
            "needs_assembly",
            "minimum_requirements_pending",
            "observations_pending",
            "ratings_pending",
            "feedback_pending",
            "review_state_attention",
        ),
    ),
    (
        "quillan", "open_feedback_export",
        "Inspect feedback export in Quillan.",
        (
            "feedback_export_pending",
        ),
    ),
    (
        "quillan", "open_share_results",
        "Inspect Results sharing in Quillan.",
        (
            "results_registration_pending",
            "results_registration_update",
            "results_native_state_attention",
            "results_manifest_pending",
            "results_publication_pending",
            "results_supersession_pending",
            "results_republication_attention",
            "results_publication_state_attention",
        ),
    ),
    (
        "concord", "open_activity_plan",
        "Inspect Activity planning in Concord.",
        (
            "plan_prepare",
            "plan_unresolved_placements",
            "plan_approve",
            "plan_apply",
        ),
    ),
    (
        "concord", "open_activity_prepare",
        "Inspect Activity preparation in Concord.",
        (
            "prepare_materials",
            "prepare_routes_pending",
            "prepare_recovery",
        ),
    ),
    (
        "concord", "open_activity_collect",
        "Inspect evidence collection in Concord.",
        (
            "collect_assembly",
            "collect_author_confirmation",
            "collect_subject_confirmation",
        ),
    ),
    (
        "concord", "open_activity_review",
        "Inspect Activity review/moderation in Concord.",
        (
            "review_first",
            "review_attention",
            "review_moderation",
            "review_post_moderation",
        ),
    ),
    (
        "concord", "open_activity_score",
        "Inspect Activity scoring in Concord.",
        (
            "score_ready",
        ),
    ),
    (
        "concord", "open_activity_share",
        "Inspect Activity Results sharing in Concord.",
        (
            "share_inspect",
            "share_withdrawn",
            "share_manifest",
            "share_publish",
            "share_supersede",
        ),
    ),
    (
        "meridian", "open_new_evidence",
        "Inspect New Evidence in Meridian.",
        (
            "evidence_review_pending",
        ),
    ),
    (
        "meridian", "open_grade_items",
        "Inspect Grade Items in Meridian.",
        (
            "membership_review_pending",
        ),
    ),
    (
        "meridian", "open_attempt_decisions",
        "Inspect Attempt Decisions in Meridian.",
        (
            "attempt_decision_pending",
        ),
    ),
    (
        "meridian", "open_exclusions",
        "Inspect Exclusions in Meridian.",
        (
            "contract_unsupported",
            "source_withdrawn",
            "source_superseded",
        ),
    ),
    (
        "meridian", "open_standards_review",
        "Inspect Standards Review in Meridian.",
        (
            "native_value_unmapped",
        ),
    ),
    (
        "meridian", "open_calculation_preview",
        "Inspect Calculation Preview in Meridian.",
        (
            "grade_item_calculation_stale",
            "academic_period_calculation_stale",
        ),
    ),
    (
        "meridian", "open_preview_grades",
        "Inspect Preview Grades in Meridian.",
        (
            "grade_result_stale",
        ),
    ),
    (
        "meridian", "open_snapshots",
        "Inspect Snapshots in Meridian.",
        (
            "reporting_publication_changed",
            "reporting_snapshot_refresh_needed",
            "reporting_snapshot_selection_pending",
        ),
    ),
    (
        "meridian", "open_create_planning_signal",
        "Inspect planning review in Meridian; no automatic signal creation.",
        (
            "planning_review_pending",
            "planning_review_selection_pending",
            "planning_review_stale",
        ),
    ),
    (
        "portia", "open_complete_follow_up",
        "Inspect Follow-Ups in Portia.",
        (
            "follow_up_due",
            "follow_up_overdue",
        ),
    ),
    (
        "portia", "open_add_information",
        "Inspect reviews requiring information in Portia.",
        (
            "review_incomplete",
        ),
    ),
    (
        "portia", "open_advanced_tools",
        "Inspect the appropriate Advanced Tools view in Portia; no automatic repair.",
        (
            "integrity_conflict",
            "integrity_review_required",
            "recovery_required",
            "quarantine_active",
            "derived_state_stale",
        ),
    ),
    (
        "portia", "open_manage_support",
        "Inspect Support Processes in Portia.",
        (
            "support_process_review_due",
            "support_process_review_overdue",
            "support_process_dependency_attention",
        ),
    ),
)
_REVIEWED: Final[dict[tuple[str, str], tuple[str, str]]] = {
    (owner, f"{owner}_{suffix}"): (action, guidance)
    for owner, action, guidance, suffixes in _GROUPS
    for suffix in suffixes
}


def reviewed_manual_guidance(
    owner: str, code: str, action: ModuleOwnerActionRef | None,
) -> str | None:
    """A missing or mismatched reference never yields a specific destination."""
    if (
        type(owner) is not str or type(code) is not str
        or type(action) is not ModuleOwnerActionRef
        or type(action.module_id) is not str or action.module_id != owner
        or type(action.action_id) is not str
    ):
        return None
    expected = _REVIEWED.get((owner, code))
    if expected is None or action.action_id != expected[0]:
        return None
    return expected[1]


def allowed_manual_guidance(owner: str, label: str, guidance: object) -> bool:
    """Revalidate minimized guidance at the presentation boundary."""
    return guidance is None or (
        type(guidance) is str
        and any(
            owner == reviewed_owner
            and label == label_for_attention_category(reviewed_owner, code)
            and guidance == expected[1]
            for (reviewed_owner, code), expected in _REVIEWED.items()
        )
    )
