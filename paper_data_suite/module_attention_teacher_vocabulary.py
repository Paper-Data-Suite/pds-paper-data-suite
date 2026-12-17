"""Teacher wording for the already validated Suite attention display.

The released label and guidance policies remain the admission authority.
No provider text, category code, or action identifier is accepted here.
"""

from __future__ import annotations

_LABELS = {
    "Incomplete answer-sheet attempts need review":
        "Incomplete answer-sheet attempts to review",
    "Returned-paper scans need review":
        "Returned-paper scans to review",
    "Results need Academic Work registration":
        "Results to register as Academic Work",
    "Results need a current publication manifest":
        "Current publication manifest to prepare",
    "Results ready for teacher-approved publication":
        "Results ready to publish with approval",
    "Newer results ready for teacher-approved replacement":
        "Newer results ready to replace published results",
    "Withdrawn results publication needs review":
        "Withdrawn results publication to review",
    "Results-sharing state needs inspection":
        "Results sharing needs review",
    "Returned-paper scan review needed":
        "Returned-paper scans to review",
    "Post-dispatch recovery needs review":
        "Recovery after paper dispatch to review",
    "Routed evidence awaits submission assembly":
        "Returned work to assemble into submissions",
    "Minimum-requirement review pending":
        "Submissions to check for minimum requirements",
    "Review observations pending":
        "Review observations to record",
    "Focus Standard ratings pending":
        "Focus Standard ratings to complete",
    "Teacher feedback pending":
        "Teacher feedback to complete",
    "Feedback export missing or outdated":
        "Feedback export missing or out of date",
    "Review state needs inspection":
        "Assignment reviews needing attention",
    "Results registration needs review":
        "Results registration to review",
    "Completed-result state needs inspection":
        "Completed results to review",
    "Current results need a publication manifest":
        "Current publication manifest to prepare",
    "Withdrawn publication needs further review":
        "Withdrawn results publication to review",
    "Results publication state needs inspection":
        "Results sharing needs review",
    "Group plans need preparation":
        "Group plans to prepare",
    "Group placements remain unresolved":
        "Group placements to resolve",
    "Group plans await teacher approval":
        "Group plans to approve",
    "Approved group plans ready to apply":
        "Approved group plans to apply",
    "Packet materials need preparation":
        "Activity packets to prepare",
    "Packet routing needs recovery":
        "Packet routing recovery to review",
    "Packet generation needs recovery":
        "Packet generation recovery to review",
    "Returned evidence awaits assembly":
        "Returned work to assemble",
    "Returned evidence needs author confirmation":
        "Authors of returned work to confirm",
    "Returned evidence needs subject confirmation":
        "Subjects of returned work to confirm",
    "Assembled evidence ready for first review":
        "Assembled work ready for first review",
    "Evidence review needs teacher attention":
        "Work reviews needing attention",
    "Reviewed evidence awaits moderation":
        "Reviewed work awaiting moderation",
    "Review needs update after moderation":
        "Reviews to update after moderation",
    "Reviewed evidence ready for scoring":
        "Reviewed work ready to score",
    "Withdrawn publication needs teacher review":
        "Withdrawn results publication to review",
    "Registered result needs a publication manifest":
        "Registered results need a publication manifest",
    "Current result ready for teacher-approved publication":
        "Results ready to publish with approval",
    "Newer result ready to replace published result":
        "Newer results ready to replace published results",
    "New evidence needs review":
        "New evidence to review",
    "Grade Item membership needs review":
        "Grade Item membership to review",
    "Attempt decisions pending":
        "Attempt decisions to make",
    "Evidence contract needs owner review":
        "Evidence Meridian cannot use yet",
    "Withdrawn evidence source needs review":
        "Withdrawn evidence sources to review",
    "Superseded evidence source needs review":
        "Replaced evidence sources to review",
    "Native evidence value mapping needs review":
        "Evidence values needing mapping review",
    "Grade Item calculation needs review":
        "Grade Item calculations to review",
    "Academic Period calculation needs review":
        "Academic Period calculations to review",
    "Selected Grade result needs review":
        "Selected Grade results to review",
    "Reporting publication basis changed":
        "Published results used for reporting have changed",
    "Selected reporting snapshot needs refresh review":
        "Selected reporting snapshot needs an update review",
    "Reporting snapshot replacement awaits selection":
        "Replacement reporting snapshot to select",
    "Planning review pending":
        "Planning previews to review",
    "Planning review selection pending":
        "Accepted planning reviews to select",
    "Selected planning review needs update":
        "Selected planning review needs an update",
    "Follow-Ups due":
        "Follow-ups due",
    "Follow-Ups overdue":
        "Overdue follow-ups",
    "Reviews incomplete":
        "Reviews to complete",
    "Integrity conflicts need review":
        "Conflicting records to review",
    "Integrity findings need review":
        "Record integrity findings to review",
    "Recovery inspection required":
        "Recovery work to review",
    "Active Quarantine needs owner attention":
        "Quarantined records to review",
    "Derived state needs review":
        "Out-of-date calculated support information to review",
    "Support Process reviews due":
        "Support Process reviews due",
    "Support Process reviews overdue":
        "Overdue Support Process reviews",
    "Support Process dependencies need review":
        "Support Process dependencies to review",
    "Module attention item":
        "Work to review in this application",
}

_GUIDANCE = {
    "Review returned-paper scans and incomplete attempts in ScoreForm.":
        "Review returned-paper scans and incomplete attempts in ScoreForm.",
    "Inspect Results sharing in ScoreForm.":
        "Review Results sharing in ScoreForm.",
    "Inspect returned-paper scan review in Quillan.":
        "Review returned-paper scan review in Quillan.",
    "Inspect post-dispatch recovery in Quillan.":
        "Review post-dispatch recovery in Quillan.",
    "Inspect the assignment review queue in Quillan.":
        "Review the assignment review queue in Quillan.",
    "Inspect feedback export in Quillan.":
        "Review feedback export in Quillan.",
    "Inspect Results sharing in Quillan.":
        "Review Results sharing in Quillan.",
    "Inspect Activity planning in Concord.":
        "Review Activity planning in Concord.",
    "Inspect Activity preparation in Concord.":
        "Review Activity preparation in Concord.",
    "Inspect evidence collection in Concord.":
        "Review evidence collection in Concord.",
    "Inspect Activity review/moderation in Concord.":
        "Review Activity review/moderation in Concord.",
    "Inspect Activity scoring in Concord.":
        "Review Activity scoring in Concord.",
    "Inspect Activity Results sharing in Concord.":
        "Review Activity Results sharing in Concord.",
    "Inspect New Evidence in Meridian.":
        "Review New Evidence in Meridian.",
    "Inspect Grade Items in Meridian.":
        "Review Grade Items in Meridian.",
    "Inspect Attempt Decisions in Meridian.":
        "Review Attempt Decisions in Meridian.",
    "Inspect Exclusions in Meridian.":
        "Review Exclusions in Meridian.",
    "Inspect Standards Review in Meridian.":
        "Review Standards Review in Meridian.",
    "Inspect Calculation Preview in Meridian.":
        "Review Calculation Preview in Meridian.",
    "Inspect Preview Grades in Meridian.":
        "Review Preview Grades in Meridian.",
    "Inspect Snapshots in Meridian.":
        "Review Snapshots in Meridian.",
    "Inspect planning review in Meridian; no automatic signal creation.":
        "Review planning review in Meridian; no automatic signal creation.",
    "Inspect Follow-Ups in Portia.":
        "Review Follow-Ups in Portia.",
    "Inspect reviews requiring information in Portia.":
        "Review reviews requiring information in Portia.",
    "Inspect the appropriate Advanced Tools view in Portia; no automatic repair.":
        "Review the appropriate Advanced Tools view in Portia; no automatic repair.",
    "Inspect Support Processes in Portia.":
        "Review Support Processes in Portia.",
}


def teacher_label(label: str) -> str:
    return _LABELS.get(label, "Work to review in this application")


def teacher_guidance(guidance: str | None, application: str) -> str:
    if guidance is None:
        return f"Review this item in {application}."
    return _GUIDANCE.get(guidance, f"Review this item in {application}.")
