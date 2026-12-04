"""Suite #20 Slice C: source-reviewed, nonauthorizing attention label policy.

A structurally valid Core owner label or notice is *not* privacy-reviewed.
Only these exact (module_id, code) pairs, independently reviewed against the
four pinned public release sources, receive fixed teacher-facing labels.
Unknown codes (including source-created private text) stay generic.

Suite #21 owns this release-pinned table; it does not trust or print producer
report labels, class/work references, notice summaries or action metadata.
"""

from __future__ import annotations

from types import MappingProxyType
from typing import Final, Mapping

from paper_data_suite.evergreen_local_registry import APPROVED_COMPONENTS

GENERIC_ATTENTION_LABEL: Final[str] = "Module attention item"
_APPROVED_IDS: Final[frozenset[str]] = frozenset(
    item.component_id for item in APPROVED_COMPONENTS if item.launchable
)

# Source review: approved literal labels for the exact published wheels:
# ScoreForm v0.13.0 scoreform/attention_model.py (8 fixed codes);
# Quillan v0.10.6 quillan/attention_provider.py (17 fixed codes);
# Concord v0.3.4 concord/workflows/activity_attention.py (20 fixed codes).
# Wording names workflow states, never an individual or academic judgment.
# A future version/code must undergo new review; do not import provider labels.
_REVIEWED_LABELS: Final[Mapping[tuple[str, str], str]] = MappingProxyType({
    # ScoreForm: scan and results-sharing attention
    ("scoreform", "scoreform_incomplete_attempt"):
        "Incomplete answer-sheet attempts need review",
    ("scoreform", "scoreform_scan_review"):
        "Returned-paper scans need review",
    ("scoreform", "scoreform_results_registration_pending"):
        "Results need Academic Work registration",
    ("scoreform", "scoreform_results_manifest_pending"):
        "Results need a current publication manifest",
    ("scoreform", "scoreform_results_publication_pending"):
        "Results ready for teacher-approved publication",
    ("scoreform", "scoreform_results_supersession_pending"):
        "Newer results ready for teacher-approved replacement",
    ("scoreform", "scoreform_results_publication_recovery"):
        "Withdrawn results publication needs review",
    ("scoreform", "scoreform_results_state_attention"):
        "Results-sharing state needs inspection",
    # Quillan: paper, review, feedback and sharing states
    ("quillan", "quillan_scan_review"):
        "Returned-paper scan review needed",
    ("quillan", "quillan_post_dispatch_review"):
        "Post-dispatch recovery needs review",
    ("quillan", "quillan_needs_assembly"):
        "Routed evidence awaits submission assembly",
    ("quillan", "quillan_minimum_requirements_pending"):
        "Minimum-requirement review pending",
    ("quillan", "quillan_observations_pending"):
        "Review observations pending",
    ("quillan", "quillan_ratings_pending"):
        "Focus Standard ratings pending",
    ("quillan", "quillan_feedback_pending"):
        "Teacher feedback pending",
    ("quillan", "quillan_feedback_export_pending"):
        "Feedback export missing or outdated",
    ("quillan", "quillan_review_state_attention"):
        "Review state needs inspection",
    ("quillan", "quillan_results_registration_pending"):
        "Results need Academic Work registration",
    ("quillan", "quillan_results_registration_update"):
        "Results registration needs review",
    ("quillan", "quillan_results_native_state_attention"):
        "Completed-result state needs inspection",
    ("quillan", "quillan_results_manifest_pending"):
        "Current results need a publication manifest",
    ("quillan", "quillan_results_publication_pending"):
        "Results ready for teacher-approved publication",
    ("quillan", "quillan_results_supersession_pending"):
        "Newer results ready for teacher-approved replacement",
    ("quillan", "quillan_results_republication_attention"):
        "Withdrawn publication needs further review",
    ("quillan", "quillan_results_publication_state_attention"):
        "Results publication state needs inspection",
    # Concord: plan → prepare → collect → review → score → share
    ("concord", "concord_plan_prepare"):
        "Group plans need preparation",
    ("concord", "concord_plan_unresolved_placements"):
        "Group placements remain unresolved",
    ("concord", "concord_plan_approve"):
        "Group plans await teacher approval",
    ("concord", "concord_plan_apply"):
        "Approved group plans ready to apply",
    ("concord", "concord_prepare_materials"):
        "Packet materials need preparation",
    ("concord", "concord_prepare_routes_pending"):
        "Packet routing needs recovery",
    ("concord", "concord_prepare_recovery"):
        "Packet generation needs recovery",
    ("concord", "concord_collect_assembly"):
        "Returned evidence awaits assembly",
    ("concord", "concord_collect_author_confirmation"):
        "Returned evidence needs author confirmation",
    ("concord", "concord_collect_subject_confirmation"):
        "Returned evidence needs subject confirmation",
    ("concord", "concord_review_first"):
        "Assembled evidence ready for first review",
    ("concord", "concord_review_attention"):
        "Evidence review needs teacher attention",
    ("concord", "concord_review_moderation"):
        "Reviewed evidence awaits moderation",
    ("concord", "concord_review_post_moderation"):
        "Review needs update after moderation",
    ("concord", "concord_score_ready"):
        "Reviewed evidence ready for scoring",
    ("concord", "concord_share_inspect"):
        "Results-sharing state needs inspection",
    ("concord", "concord_share_withdrawn"):
        "Withdrawn publication needs teacher review",
    ("concord", "concord_share_manifest"):
        "Registered result needs a publication manifest",
    ("concord", "concord_share_publish"):
        "Current result ready for teacher-approved publication",
    ("concord", "concord_share_supersede"):
        "Newer result ready to replace published result",
})


def label_for_attention_category(owner_id: object, code: object) -> str:
    """Never echo unknown/unreviewed Core owner-supplied strings to teachers."""
    if type(owner_id) is not str or owner_id not in _APPROVED_IDS:
        return GENERIC_ATTENTION_LABEL
    if type(code) is not str:
        return GENERIC_ATTENTION_LABEL
    return _REVIEWED_LABELS.get((owner_id, code), GENERIC_ATTENTION_LABEL)


def allowed_attention_label(owner_id: object, label: object) -> bool:
    """Validate *displayed* literals against the Suite source-review policy."""
    return (
        type(owner_id) is str
        and owner_id in _APPROVED_IDS
        and type(label) is str
        and (
            label == GENERIC_ATTENTION_LABEL
            or label in (
                value
                for (approved_owner, _), value in _REVIEWED_LABELS.items()
                if approved_owner == owner_id
            )
        )
    )
