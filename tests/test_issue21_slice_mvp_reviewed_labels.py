"""Source-reviewed exact released-owner labels; private text stays unrendered.

Pinned source contract (reviewed 2026-11-30):
ScoreForm v0.13.0 attention_model.py,
Quillan v0.10.6 attention_provider.py,
Concord v0.3.4 workflows/activity_attention.py;
Meridian v0.4.3 proficiency_attention.py and Portia v0.2.0 attention taxonomy.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from paper_data_suite.evergreen_local_registry import APPROVED_COMPONENTS
from paper_data_suite.module_attention_label_policy import (
    _REVIEWED_LABELS,
    GENERIC_ATTENTION_LABEL,
    allowed_attention_label,
    label_for_attention_category,
)
from paper_data_suite.module_attention_projection import (
    AttentionItem,
    AttentionModuleRow,
    AttentionProjection,
)
from paper_data_suite.module_attention_rendering import (
    filter_attention_projection,
    format_attention_display,
)

_EXPECTED_CODES: dict[str, tuple[str, ...]] = {
    "scoreform": (
        "scoreform_incomplete_attempt",
        "scoreform_scan_review",
        "scoreform_results_registration_pending",
        "scoreform_results_manifest_pending",
        "scoreform_results_publication_pending",
        "scoreform_results_supersession_pending",
        "scoreform_results_publication_recovery",
        "scoreform_results_state_attention",
    ),
    "quillan": (
        "quillan_scan_review",
        "quillan_post_dispatch_review",
        "quillan_needs_assembly",
        "quillan_minimum_requirements_pending",
        "quillan_observations_pending",
        "quillan_ratings_pending",
        "quillan_feedback_pending",
        "quillan_feedback_export_pending",
        "quillan_review_state_attention",
        "quillan_results_registration_pending",
        "quillan_results_registration_update",
        "quillan_results_native_state_attention",
        "quillan_results_manifest_pending",
        "quillan_results_publication_pending",
        "quillan_results_supersession_pending",
        "quillan_results_republication_attention",
        "quillan_results_publication_state_attention",
    ),
    "concord": (
        "concord_plan_prepare",
        "concord_plan_unresolved_placements",
        "concord_plan_approve",
        "concord_plan_apply",
        "concord_prepare_materials",
        "concord_prepare_routes_pending",
        "concord_prepare_recovery",
        "concord_collect_assembly",
        "concord_collect_author_confirmation",
        "concord_collect_subject_confirmation",
        "concord_review_first",
        "concord_review_attention",
        "concord_review_moderation",
        "concord_review_post_moderation",
        "concord_score_ready",
        "concord_share_inspect",
        "concord_share_withdrawn",
        "concord_share_manifest",
        "concord_share_publish",
        "concord_share_supersede",
    ),
    "meridian": (
        "meridian_evidence_review_pending",
        "meridian_membership_review_pending",
        "meridian_attempt_decision_pending",
        "meridian_contract_unsupported",
        "meridian_source_withdrawn",
        "meridian_source_superseded",
        "meridian_native_value_unmapped",
        "meridian_grade_item_calculation_stale",
        "meridian_academic_period_calculation_stale",
        "meridian_grade_result_stale",
        "meridian_reporting_publication_changed",
        "meridian_reporting_snapshot_refresh_needed",
        "meridian_reporting_snapshot_selection_pending",
        "meridian_planning_review_pending",
        "meridian_planning_review_selection_pending",
        "meridian_planning_review_stale",
    ),
    "portia": (
        "portia_follow_up_due",
        "portia_follow_up_overdue",
        "portia_review_incomplete",
        "portia_integrity_conflict",
        "portia_integrity_review_required",
        "portia_recovery_required",
        "portia_quarantine_active",
        "portia_derived_state_stale",
        "portia_support_process_review_due",
        "portia_support_process_review_overdue",
        "portia_support_process_dependency_attention",
    ),
}


def test_exact_approved_pairs_match_pinned_release_catalogues() -> None:
    expected = {
        (owner, code)
        for owner, codes in _EXPECTED_CODES.items()
        for code in codes
    }
    assert len(expected) == 72
    assert set(_REVIEWED_LABELS) == expected
    for (owner, code), label in _REVIEWED_LABELS.items():
        assert code.startswith(owner + "_")
        assert label != GENERIC_ATTENTION_LABEL
        assert label.strip() == label
        assert "\n" not in label and "\r" not in label
        assert len(label) <= 80
        assert allowed_attention_label(owner, label)
        assert label_for_attention_category(owner, code) == label


@pytest.mark.parametrize(
    "owner",
    ("scoreform", "quillan", "concord", "meridian", "portia", "vitrine"),
)
def test_other_owner_codes_never_borrow_a_reviewed_label(owner: str) -> None:
    for other, codes in _EXPECTED_CODES.items():
        if owner != other:
            for code in codes:
                assert (
                    label_for_attention_category(owner, code)
                    == GENERIC_ATTENTION_LABEL
                )


@pytest.mark.parametrize(
    ("owner", "code"),
    [
        ("scoreform", "PRIVATE_STUDENT_ABC"),
        ("quillan", "student_name"),
        ("concord", "group_private_reference"),
        ("new_owner", "scoreform_incomplete_attempt"),
        ("scoreform", ""),
        ("", "scoreform_scan_review"),
    ],
)
def test_unknown_or_private_owner_code_has_generic_fallback(
    owner: str, code: str,
) -> None:
    assert label_for_attention_category(owner, code) == GENERIC_ATTENTION_LABEL


def _view(
    *, owner: str, code: str, count: int = 3,
) -> AttentionProjection:
    modules: list[AttentionModuleRow] = []
    for component in APPROVED_COMPONENTS:
        if not component.launchable:
            continue
        items = (
            (
                AttentionItem(
                    owner_id=owner,
                    count=count,
                    code=code,
                    class_id=None,
                    work_ref=None,
                    action=None,
                ),
            )
            if component.component_id == owner
            else ()
        )
        modules.append(
            AttentionModuleRow(
                module_id=component.component_id,
                display_name=component.display_name,
                state="evaluated_items" if items else "not_evaluated",
                metadata_state="declared_unvalidated",
                profile_state="valid",
                items=items,
            )
        )
    return AttentionProjection(
        modules=tuple(modules),
        coverage="partial",
        evaluated_modules=1,
        unapproved_result_count=0,
        requested_class_id=None,
    )


def test_published_scoreform_code_becomes_actionable_without_source_text() -> None:
    display = filter_attention_projection(
        _view(owner="scoreform", code="scoreform_incomplete_attempt"),
    )
    content = format_attention_display(display)
    assert "Incomplete answer-sheet attempts need review" in content
    assert "owner count: 3" in content
    assert "Coverage: 1/6" in content
    assert "scoreform_incomplete_attempt" not in content


def test_published_concord_code_becomes_actionable_without_source_text() -> None:
    display = filter_attention_projection(
        _view(owner="concord", code="concord_review_moderation"),
    )
    content = format_attention_display(display)
    assert "Reviewed evidence awaits moderation" in content
    assert "concord_review_moderation" not in content
    assert "owner count: 3" in content


def test_unrecognized_code_cannot_leak_through_display() -> None:
    private = "PRIVATE_STUDENT_NAME_NEVER_SHOW"
    display = filter_attention_projection(_view(owner="scoreform", code=private))
    text = format_attention_display(display)
    assert GENERIC_ATTENTION_LABEL in text
    assert private not in text


def test_forged_cross_owner_label_rejected_by_renderer() -> None:
    display = filter_attention_projection(
        _view(owner="scoreform", code="scoreform_incomplete_attempt"),
    )
    foreign_label = label_for_attention_category(
        "concord", "concord_review_moderation",
    )
    forged_item = replace(display.rows[0].items[0], category_label=foreign_label)
    forged_row = replace(display.rows[0], items=(forged_item,))
    forged = replace(display, rows=(forged_row, *display.rows[1:]))
    with pytest.raises(ValueError, match="invalid_attention_display"):
        format_attention_display(forged)


def test_nonstring_codes_never_receive_reviewed_label() -> None:
    assert label_for_attention_category("scoreform", None) == GENERIC_ATTENTION_LABEL
    assert label_for_attention_category("scoreform", 42) == GENERIC_ATTENTION_LABEL
    assert not allowed_attention_label("scoreform", "PRIVATE_STUDENT_NAME")
