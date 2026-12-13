"""Issue #22 C: genuine installed class attention on native Windows.

Reuses #63 isolated official-wheel provisioning. Owner state fixtures adapted
from released Meridian #58 smoke and Portia #49/#52 tests. Only terminal input
is scripted. No live workspace access.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from scripts.issue63_installed_acceptance import qualify

CASES = (
    "exact_composition_and_unselected",
    "native_taxonomies_and_seed",
    "meridian_positive",
    "portia_positive",
    "all_five_class_owners",
    "empty_exact_class_and_year",
    "selected_custody_failure_isolated",
    "native_partial_distinct_from_clear",
    "support_process_and_recovery",
)

_CHILD = r'''
import hashlib
import importlib
import importlib.metadata as metadata
import json
import os
import sys
import sysconfig
from datetime import UTC, datetime, timedelta, timezone
from io import StringIO
from pathlib import Path

from pds_core import workspace
from pds_core.academic_periods import AcademicPeriodRef
from pds_core.class_metadata import (
    create_class_metadata, write_class_metadata_for_class,
)
from pds_core.classes import ensure_class_folder, write_class_roster
from pds_core.module_operations import ModuleOperationsRequest, invoke_module_attention
from pds_core.provider_diagnostics import diagnose_selected_core_provider
from pds_core.rosters import create_roster
from pds_core.routes import module_work_collection_dir, classes_dir
from pds_core.school_years import open_school_year

from paper_data_suite.module_attention_explicit_evaluation import (
    evaluate_explicit_selected_attention,
)
from paper_data_suite.module_attention_installed_custody import inspect_installed_owner
from paper_data_suite.module_attention_label_policy import (
    GENERIC_ATTENTION_LABEL, label_for_attention_category,
)
from paper_data_suite.module_attention_teacher_workflow import _current_context
from paper_data_suite.teacher_home import run_teacher_home

assert sys.flags.isolated
prefix = Path(sys.prefix).resolve()
assert prefix != Path(sys.base_prefix).resolve()
assert not any(key.upper().startswith("PDS_") for key in os.environ)
assert not any(key.upper() == "PYTHONPATH" for key in os.environ)
pins = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
versions = {
    pin["distribution"]: metadata.version(pin["distribution"]) for pin in pins
}
for pin in pins:
    assert versions[pin["distribution"]] == pin["version"]
assert versions["pds-core"] == "0.6.7"
assert versions["pds-meridian"] == "0.4.3"
assert versions["pds-portia"] == "0.2.0"
assert versions["pds-vitrine"] == "0.3.0"
root = (Path.cwd() / "synthetic-workspace").resolve()
wheelhouse = (Path.cwd() / "wheels").resolve()
os.environ["PDS_ATTENTION_WHEELHOUSE"] = str(wheelhouse)
os.environ["PDS_WORKSPACE_ROOT"] = str(root)
OWNER_SET = ("scoreform", "quillan", "concord", "meridian", "portia")
YEAR = "2026-2027"
CLASS_ID = "class_a"
SCHOOL_YEAR = YEAR
PERIOD = AcademicPeriodRef(YEAR, "q1")
NOW = datetime(2026, 9, 20, 12, 0, tzinfo=UTC)
CREATED = "2026-09-20T09:00:00-04:00"

def start(name):
    print("PDS22_CASE_STARTED=" + name, flush=True)

def done(name):
    print("PDS22_CASE_PASSED=" + name, flush=True)

def snapshot(path):
    return {
        str(item.relative_to(path)):
        hashlib.sha256(item.read_bytes()).hexdigest() if item.is_file() else "dir"
        for item in path.rglob("*")
    }

def refused(*args, **kwargs):
    raise AssertionError("unrelated action")

class Terminal(StringIO):
    def isatty(self):
        return True

def home(choices):
    terminal = Terminal(choices)
    output = Terminal()
    result = run_teacher_home(
        input_stream=terminal, output=output, launch=refused,
        doctor=refused, show_help=refused,
    )
    assert result == 0 and terminal.read() == ""
    value = output.getvalue()
    for token in (
        "student_001", "student_private", "Private synthetic",
        "evt_issue52", "rvw_issue52", "evt_alpha", "ep_alpha",
        "fup_due", "fup_overdue", "snapshot_a", "snapshot_b",
        "quarter_grade_report", "Synthetic learner", "Synthetic Teacher",
        "open_snapshots", "open_add_information", "op_create_actor", "sup_alpha",
        str(root),
    ):
        assert token not in value, "private token reached Suite display"
    return value

def selection(class_id):
    context = _current_context()
    assert context is not None and context.year == YEAR
    return str(context.classes.index(class_id) + 1)

def view(class_id, choice, confirm="e", browse=""):
    return home(f"10\n{selection(class_id)}\n{choice}\n{confirm}\n"
                + (browse + "\n" if confirm == "e" else "") + "q\n")

def row_count(text, label, count=1):
    assert f"{label} (owner count: {count})" in text, label

def evaluate(owners, class_id=CLASS_ID, *, year=YEAR, confirmed=True):
    return evaluate_explicit_selected_attention(
        teacher_confirmed=confirmed, wheelhouse=wheelhouse,
        workspace_root=root, active_school_year=year, class_id=class_id,
        requested_owners=owners,
    )

def native(owner, class_id, year=YEAR):
    diagnostic = diagnose_selected_core_provider(
        provider_kind="module_operations",
        entry_point_name=owner, expected_distribution="pds-" + owner,
    )
    assert diagnostic.code == "provider.valid"
    assert diagnostic.validated_profile is not None
    return invoke_module_attention(
        diagnostic.validated_profile,
        ModuleOperationsRequest(workspace_root=root, active_school_year=year,
                                class_id=class_id),
    )

start("exact_composition_and_unselected")
for pin in pins:
    if pin["role"] != "suite":
        wheel = wheelhouse / pin["wheel"]
        assert hashlib.sha256(wheel.read_bytes()).hexdigest() == pin["sha256"]
workspace.ensure_workspace_root(root)
workspace.save_workspace_root(root)
open_school_year(root, YEAR, opened_at=datetime(2026, 9, 8, tzinfo=UTC))
for class_id in ("class_a", "class_empty", "class_other"):
    ensure_class_folder(root, class_id)
    for owner in OWNER_SET[:3]:
        module_work_collection_dir(root, class_id, owner).mkdir(
            parents=True, exist_ok=True,
        )
    write_class_roster(root, create_roster(class_id, [
        {"student_id": "student_private", "last_name": "Private",
         "first_name": "Synthetic", "period": "2"},
        {"student_id": "student_001", "last_name": "Private",
         "first_name": "Second", "period": "2"},
    ]))
    write_class_metadata_for_class(root, create_class_metadata(
        class_id, YEAR, created_at=datetime(2026, 9, 1, tzinfo=UTC),
    ))
before = snapshot(root)
for owner in OWNER_SET:
    assert inspect_installed_owner(wheelhouse, owner).payload_matched, owner
assert inspect_installed_owner(wheelhouse, "vitrine").code == "owner_unapproved"
assert evaluate(("vitrine",)).code == "scope_refused"
assert evaluate(("meridian",), confirmed=False).code == "approval_required"
assert evaluate(("portia",), year="2025-2026").code == "scope_refused"
assert evaluate(("meridian",), "missing_class").code == "scope_refused"
for choice in ("5", "6", "7"):
    assert "Cancelled. No attention evaluation started." in view(
        CLASS_ID, choice, "b",
    )
assert snapshot(root) == before
assert not any(
    name.split(".")[0] in {*OWNER_SET, "vitrine"} for name in sys.modules
)
done("exact_composition_and_unselected")

# Owner fixtures adapted from the released Meridian #58 smoke and
# Portia #52 smoke / #49 tests. They execute installed owner services.
from meridian.grade_preview_explanation import GradePreviewTarget
from meridian.reporting_snapshot import (
    REPORTING_DEFINITION_RECORD_TYPE,
    REPORTING_DEFINITION_SCHEMA_VERSION,
    ReportingActor,
    ReportingDefinitionReference,
    ReportingDefinitionRevision,
    ReportingSnapshotPredecessor,
)
from meridian.reporting_snapshot_preview import (
    FrozenGradeReportPreview,
    frozen_grade_report_preview_from_json_bytes,
)
from meridian.reporting_snapshot_record import (
    REPORTING_SNAPSHOT_BUILD_REQUEST_SCHEMA_VERSION,
    ReportingSnapshot,
    ReportingSnapshotBuildRequest,
    ReportingSnapshotGradeRequest,
    compose_reporting_snapshot,
    reporting_snapshot_provenance_binding,
)
from meridian.reporting_snapshot_selection import select_reporting_snapshot
from meridian.reporting_snapshot_storage import (
    write_reporting_definition_revision,
    write_reporting_snapshot,
)

def _definition() -> ReportingDefinitionRevision:
    return ReportingDefinitionRevision(
        schema_version=REPORTING_DEFINITION_SCHEMA_VERSION,
        record_type=REPORTING_DEFINITION_RECORD_TYPE,
        class_id=CLASS_ID,
        definition_id="quarter_grade_report",
        definition_revision=1,
        supersedes_revision=None,
        report_kind="grade_report",
        purpose="quarter_grade_review",
        title="Quarter Grade Report",
        target_period=PERIOD,
        intended_audience="teacher",
        actor=ReportingActor("teacher", "teacher_local"),
        rationale=None,
        revised_at=NOW,
    )


def _target() -> GradePreviewTarget:
    return GradePreviewTarget(
        class_id=CLASS_ID,
        student_id="student_001",
        target_period=PERIOD,
        calendar_revision=1,
        calculation_family="standards_based",
    )


def _preview(target: GradePreviewTarget) -> FrozenGradeReportPreview:
    data: dict[str, object] = {
        "summary": {
            "requested_count": 1,
            "available_count": 0,
            "unavailable_count": 1,
            "base_calculated_count": 0,
            "base_blocked_count": 0,
            "base_insufficient_count": 0,
            "current_count": 0,
            "stale_count": 0,
            "effective_numeric_count": 0,
            "effective_nonnumeric_count": 0,
            "effective_base_count": 0,
            "effective_override_count": 0,
            "effective_none_count": 0,
        },
        "rows": [
            {
                "target": {
                    "class_id": target.class_id,
                    "student_id": target.student_id,
                    "target_period": {
                        "school_year": target.target_period.school_year,
                        "period_id": target.target_period.period_id,
                    },
                    "calendar_revision": target.calendar_revision,
                    "calculation_family": target.calculation_family,
                },
                "status": "unavailable",
                "unavailable_reason": "no_selected_grade",
                "explanation": None,
                "observation": None,
            }
        ],
    }
    encoded = (
        json.dumps(
            data,
            ensure_ascii=False,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        + "\n"
    ).encode("utf-8")
    return frozen_grade_report_preview_from_json_bytes(encoded)


def _snapshot(
    definition: ReportingDefinitionReference,
    *,
    snapshot_id: str,
    minute: int,
    predecessor: ReportingSnapshotPredecessor | None = None,
) -> ReportingSnapshot:
    target = _target()
    request = ReportingSnapshotBuildRequest(
        schema_version=REPORTING_SNAPSHOT_BUILD_REQUEST_SCHEMA_VERSION,
        definition_reference=definition,
        grade_requests=(
            ReportingSnapshotGradeRequest(target=target, work_evidence=None),
        ),
        actor=ReportingActor("teacher", "teacher_local"),
        rationale="Freeze reviewed report.",
        requested_at=NOW,
        predecessor=predecessor,
    )
    return compose_reporting_snapshot(
        snapshot_id=snapshot_id,
        build_request=request,
        report_preview=_preview(target),
        provenance_bindings=(
            reporting_snapshot_provenance_binding(
                authority_kind="academic_period_calendar",
                reference_kind="academic_period_calendar_reference",
                reference={
                    "school_year": SCHOOL_YEAR,
                    "calendar_revision": 1,
                },
            ),
        ),
        created_at=NOW + timedelta(minutes=minute),
    )


def _seed_real_replacement_pending(workspace: Path) -> None:
    definition = write_reporting_definition_revision(
        workspace,
        _definition(),
    ).stored
    first = write_reporting_snapshot(
        workspace,
        _snapshot(
            definition.reference,
            snapshot_id="snapshot_a",
            minute=0,
        ),
    ).stored
    predecessor = ReportingSnapshotPredecessor(
        relationship="replaces_for_current_use",
        snapshot_reference=first.reference,
    )
    write_reporting_snapshot(
        workspace,
        _snapshot(
            definition.reference,
            snapshot_id="snapshot_b",
            minute=5,
            predecessor=predecessor,
        ),
    )
    select_reporting_snapshot(
        workspace,
        first.reference,
        actor=ReportingActor("teacher", "teacher_local"),
        rationale="Keep predecessor current until replacement review.",
        decided_at=NOW + timedelta(minutes=10),
        expected_current=None,
    )

from portia.models import PortiaRecord, parse_portia_record
from portia.models.references import ExactPortiaWorkRef
from portia.storage import PortiaRepository
from portia.storage.repository import StoredRecord
from portia.storage.series import OperationJournalStore
from portia.workflows import (
    FollowUpWorkflowService, SupportProcessWorkflowService,
    SupportProcessParticipantWorkflowService, DependencyWorkflowService,
    support_process_participant_reference,
)

TIMESTAMP = "2026-08-26T12:00:00-04:00"
AGENT = {"type": "system_process", "process_id": "workflow_test"}


def event_wire(
    *,
    class_id: str = "class_a",
    event_id: str = "evt_alpha",
    status: str = "active",
    updated_at: str = TIMESTAMP,
    creation_source: dict[str, object] | None = None,
    created_at: str = TIMESTAMP,
    created_by: dict[str, object] | None = None,
) -> dict[str, object]:
    return {
        "schema_version": "2",
        "record_type": "portia_work",
        "work_kind": "event",
        "module_id": "portia",
        "class_id": class_id,
        "work_id": event_id,
        "school_year": "2026-2027",
        "status": status,
        "creation_source": creation_source or {"type": "digital_entry"},
        "created_at": created_at,
        "created_by": created_by or AGENT,
        "updated_at": updated_at,
        "updated_by": AGENT,
        "occurrence": {"precision": "exact", "started_at": TIMESTAMP},
        "summary": "Synthetic neutral classroom context.",
    }


def event_record(**kwargs: object) -> PortiaRecord:
    return parse_portia_record("event", "2", event_wire(**kwargs))


def event_ref(
    *, class_id: str = "class_a", event_id: str = "evt_alpha", version: str = "2"
) -> ExactPortiaWorkRef:
    return ExactPortiaWorkRef(
        class_id=class_id,
        work_id=event_id,
        work_kind="event",
        contract_version=version,
    )


def participant_wire(
    *,
    participant_id: str = "ep_alpha",
    class_id: str = "class_a",
    event_id: str = "evt_alpha",
    subject: dict[str, object] | None = None,
    status: str = "active",
    updated_at: str = TIMESTAMP,
    creation_source: dict[str, object] | None = None,
    created_at: str = TIMESTAMP,
    created_by: dict[str, object] | None = None,
) -> dict[str, object]:
    return {
        "schema_version": "3",
        "record_type": "event_participant",
        "module_id": "portia",
        "class_id": class_id,
        "work_id": event_id,
        "participant_id": participant_id,
        "status": status,
        "subject": subject
        or {
            "kind": "roster_student",
            "roster_student_ref": {
                "class_id": class_id,
                "student_id": "student_1",
            },
            "display_snapshot": {"display_name": "Same Display"},
        },
        "creation_source": creation_source or {"type": "digital_entry"},
        "created_at": created_at,
        "created_by": created_by or AGENT,
        "updated_at": updated_at,
        "updated_by": AGENT,
    }


def participant_record(**kwargs: object) -> PortiaRecord:
    return parse_portia_record(
        "event_participant", "3", participant_wire(**kwargs)
    )

def _follow_up_record(
    *,
    follow_up_id: str,
    planned_timing: dict[str, object],
    workflow_state: str = "scheduled",
    status: str = "active",
) -> PortiaRecord:
    return parse_portia_record(
        "follow_up",
        "1",
        {
            "schema_version": "1",
            "record_type": "follow_up",
            "module_id": "portia",
            "class_id": "class_a",
            "work_kind": "event",
            "work_id": "evt_alpha",
            "follow_up_id": follow_up_id,
            "status": status,
            "target": {
                "kind": "event_participant",
                "record_ref": {
                    "record_kind": "event_participant",
                    "record_id": "ep_alpha",
                    "contract_version": "3",
                },
            },
            "owner": {
                "kind": "represented_human",
                "person": {
                    "kind": "local_operator",
                    "display_label": "Synthetic teacher",
                },
            },
            "purpose": {"kind": "student_check_in"},
            "planned_timing": planned_timing,
            "workflow_state": workflow_state,
            **(
                {"completed_at": CREATED}
                if workflow_state == "completed"
                else {}
            ),
            "creation_source": {"type": "digital_entry"},
            "created_at": CREATED,
            "created_by": AGENT,
            "updated_at": CREATED,
            "updated_by": AGENT,
        },
    )

def seed_review(workspace):
    work = ExactPortiaWorkRef(
        class_id=CLASS_ID,
        work_id="evt_issue52",
        work_kind="event",
        contract_version="2",
    )
    agent = {"type": "system_process", "process_id": "issue52_installed_smoke"}
    operator = {"type": "local_operator", "display_label": "Synthetic Teacher"}
    reviewer = {"kind": "local_operator", "display_label": "Synthetic Teacher"}
    timestamp = "2026-09-30T18:00:00-04:00"
    repository = PortiaRepository(workspace)
    repository.create_work(
        work,
        parse_portia_record(
            "event",
            "2",
            {
                "schema_version": "2",
                "record_type": "portia_work",
                "work_kind": "event",
                "module_id": "portia",
                "class_id": CLASS_ID,
                "work_id": "evt_issue52",
                "school_year": "2026-2027",
                "status": "active",
                "occurrence": {"precision": "exact", "started_at": timestamp},
                "summary": "Private synthetic event narrative.",
                "creation_source": {"type": "digital_entry"},
                "created_at": timestamp,
                "created_by": agent,
                "updated_at": timestamp,
                "updated_by": agent,
            },
        ),
    )
    repository.create_work_record(
        work,
        parse_portia_record(
            "review",
            "1",
            {
                "schema_version": "1",
                "record_type": "review",
                "module_id": "portia",
                "class_id": CLASS_ID,
                "work_id": "evt_issue52",
                "review_id": "rvw_issue52",
                "status": "active",
                "review_state": "open",
                "trigger": {"kind": "routine_review"},
                "question": {
                    "kind": "evidence_review",
                    "text": "Private synthetic review narrative.",
                },
                "target": {"kind": "event"},
                "reviewer": reviewer,
                "evidence_considered": [],
                "creation_source": {"type": "digital_entry"},
                "created_at": timestamp,
                "created_by": operator,
                "updated_at": timestamp,
                "updated_by": operator,
            },
        ),
    )
    return work

def seed_followups():
    repository = PortiaRepository(root)
    work = event_ref()
    repository.create_work(work, event_record(status="active"))
    repository.create_work_record(work, participant_record(
        subject={"kind": "descriptive_person",
                 "description_type": "outside_student",
                 "display_label": "Synthetic learner"},
    ))
    service = FollowUpWorkflowService(root, repository=repository)
    today = datetime.now(timezone.utc).date()
    for identifier, timing, state in (
        ("fup_due", {"kind": "window",
                     "starts_on": (today - timedelta(days=2)).isoformat(),
                     "ends_on": (today + timedelta(days=2)).isoformat()},
         "scheduled"),
        ("fup_overdue", {"kind": "date_only",
                         "date": (today - timedelta(days=30)).isoformat()},
         "scheduled"),
        ("fup_future", {"kind": "date_only",
                        "date": (today + timedelta(days=30)).isoformat()},
         "scheduled"),
        ("fup_terminal", {"kind": "date_only",
                          "date": (today - timedelta(days=30)).isoformat()},
         "completed"),
    ):
        service.create(work, _follow_up_record(
            follow_up_id=identifier, planned_timing=timing, workflow_state=state,
        ))
    other = ExactPortiaWorkRef(
        class_id="class_other", work_id="evt_other", work_kind="event",
        contract_version="2",
    )
    repository.create_work(other, event_record(
        class_id="class_other", event_id="evt_other", status="active",
    ))
    repository.create_work_record(other, parse_portia_record(
        "review", "1", {
            "schema_version": "1", "record_type": "review",
            "module_id": "portia", "class_id": "class_other",
            "work_id": "evt_other", "review_id": "rvw_other", "status": "active",
            "review_state": "open", "trigger": {"kind": "routine_review"},
            "question": {"kind": "evidence_review", "text": "Private synthetic other"},
            "target": {"kind": "event"},
            "reviewer": {
                "kind": "local_operator", "display_label": "Synthetic Teacher",
            },
            "evidence_considered": [], "creation_source": {"type": "digital_entry"},
            "created_at": TIMESTAMP, "created_by": AGENT,
            "updated_at": TIMESTAMP, "updated_by": AGENT,
        },
    ))

start("native_taxonomies_and_seed")
from meridian.proficiency_attention import meridian_attention_definitions
from portia.attention import ATTENTION_DEFINITIONS
for owner, definitions, expected in (
    ("meridian", meridian_attention_definitions(), 16),
    ("portia", ATTENTION_DEFINITIONS, 11),
):
    assert len(definitions) == expected
    for definition in definitions:
        assert (
            label_for_attention_category(owner, definition.code)
            != GENERIC_ATTENTION_LABEL
        )
for pin in pins:
    if pin["package"] in {"meridian", "portia", "pds_core", "paper_data_suite"}:
        module = importlib.import_module(pin["package"])
        assert Path(module.__file__).resolve().is_relative_to(prefix)
_seed_real_replacement_pending(root)
seed_review(root)
seed_followups()
done("native_taxonomies_and_seed")

start("meridian_positive")
before = snapshot(root)
view_m = view(CLASS_ID, "5")
row_count(view_m, "Reporting snapshot replacement awaits selection")
assert "Coverage: 1/6 modules evaluated (partial)" in view_m
assert "Portia: Attention not evaluated" in view_m
assert snapshot(root) == before
done("meridian_positive")

start("portia_positive")
view_p = view(CLASS_ID, "6")
row_count(view_p, "Reviews incomplete")
row_count(view_p, "Follow-Ups due")
row_count(view_p, "Follow-Ups overdue")
assert "Coverage: 1/6 modules evaluated (partial)" in view_p
assert "Meridian: Attention not evaluated" in view_p
assert snapshot(root) == before
done("portia_positive")

start("all_five_class_owners")
view_all = view(CLASS_ID, "7")
assert "Coverage: 5/6 modules evaluated (partial)" in view_all
assert "Vitrine: Attention not evaluated" in view_all
row_count(view_all, "Reporting snapshot replacement awaits selection")
row_count(view_all, "Reviews incomplete")
row_count(view_all, "Follow-Ups due")
row_count(view_all, "Follow-Ups overdue")
assert snapshot(root) == before
view_legacy = view(CLASS_ID, "4")
assert "Coverage: 3/6 modules evaluated (partial)" in view_legacy
assert "Meridian: Attention not evaluated" in view_legacy
assert "Portia: Attention not evaluated" in view_legacy
assert snapshot(root) == before
done("all_five_class_owners")

start("empty_exact_class_and_year")
for choice, owner in (("5", "Meridian"), ("6", "Portia")):
    empty = view("class_empty", choice)
    assert f"{owner}: Evaluated: no items reported" in empty
    assert "Coverage: 1/6 modules evaluated (partial)" in empty
other = view("class_other", "6")
row_count(other, "Reviews incomplete")
assert "Follow-Ups due (" not in other and "Follow-Ups overdue (" not in other
for owner in ("meridian", "portia"):
    result = native(owner, "missing_class")
    assert result.code == "module_operations.evaluation_unavailable"
    result = native(owner, CLASS_ID, "2025-2026")
    assert result.code == "module_operations.evaluated"
    assert result.report is not None and not result.report.summaries
assert snapshot(root) == before
done("empty_exact_class_and_year")

start("selected_custody_failure_isolated")
pin = next(pin for pin in pins if pin["distribution"] == "pds-portia")
wheel = wheelhouse / pin["wheel"]
hidden = wheel.with_suffix(".withheld")
assert not hidden.exists()
wheel.rename(hidden)
try:
    incomplete = view(CLASS_ID, "7")
    assert (
        "Portia: installed release not verified; status remains unknown"
        in incomplete
    )
    assert "Coverage: 4/6 modules evaluated (partial)" in incomplete
    row_count(incomplete, "Reporting snapshot replacement awaits selection")
    assert "Reviews incomplete (" not in incomplete
finally:
    hidden.rename(wheel)
assert hashlib.sha256(wheel.read_bytes()).hexdigest() == pin["sha256"]
assert snapshot(root) == before
done("selected_custody_failure_isolated")

start("native_partial_distinct_from_clear")
bad = classes_dir(root) / "bad class!"
bad.mkdir()
partial_before = snapshot(root)
try:
    # Direct public owner contract, not broader Suite evaluation.
    for owner in ("meridian", "portia"):
        observed = native(owner, None)
        assert observed.code == "module_operations.evaluated"
        assert observed.report is not None and observed.report.notices
        assert observed.report.summaries
    assert evaluate(("meridian",), None).code == "scope_refused"
    assert evaluate(("portia",), None).code == "scope_refused"
    assert snapshot(root) == partial_before
finally:
    bad.rmdir()
assert snapshot(root) == before
done("native_partial_distinct_from_clear")

# Native #49 support-process fixture; actual lifecycle services.
T0 = "2026-08-31T10:00:00-04:00"
T5 = "2026-08-31T10:05:00-04:00"
T6 = "2026-08-31T10:06:00-04:00"
T10 = "2026-08-31T10:10:00-04:00"
T15 = "2026-08-31T10:15:00-04:00"
T20 = "2026-08-31T10:20:00-04:00"
T25 = "2026-08-31T10:25:00-04:00"
AGENT = {"type": "system_process", "process_id": "issue49_slice3_test"}


def support_work_ref() -> ExactPortiaWorkRef:
    return ExactPortiaWorkRef(
        class_id="class_a",
        work_id="sup_alpha",
        work_kind="support_process",
        contract_version="1",
    )


def root_record(
    *,
    status: str = "proposed",
    workflow_state: str = "planning",
    review_on: str | None = None,
    updated_at: str = T0,
) -> PortiaRecord:
    data: dict[str, object] = {
        "schema_version": "1",
        "record_type": "portia_work",
        "work_kind": "support_process",
        "module_id": "portia",
        "class_id": "class_a",
        "work_id": "sup_alpha",
        "school_year": "2026-2027",
        "status": status,
        "workflow_state": workflow_state,
        "summary": "Synthetic bounded Support Process.",
        "initiation": {
            "kind": "teacher_identified_need", "detail": "Synthetic planning need.",
        },
        "creation_source": {"type": "digital_entry"},
        "created_at": T0,
        "created_by": AGENT,
        "updated_at": updated_at,
        "updated_by": AGENT,
    }
    if review_on is not None:
        data["review_on"] = review_on
    return parse_portia_record("support_process", "1", data)


def support_participant_record(
    participant_id: str,
    *,
    status: str = "proposed",
    updated_at: str = T0,
) -> PortiaRecord:
    return parse_portia_record(
        "support_process_participant",
        "1",
        {
            "schema_version": "1",
            "record_type": "support_process_participant",
            "module_id": "portia",
            "class_id": "class_a",
            "work_id": "sup_alpha",
            "participant_id": participant_id,
            "status": status,
            "person": {
                "kind": "descriptive_person",
                "description_type": "outside_student",
                "display_label": f"Synthetic learner {participant_id}",
            },
            "contexts": [{"kind": "supported_person"}],
            "creation_source": {"type": "digital_entry"},
            "created_at": T0,
            "created_by": AGENT,
            "updated_at": updated_at,
            "updated_by": AGENT,
        },
    )


def dependency_record(
    *,
    dependency_id: str,
    target_id: str,
    strength: str = "required",
) -> PortiaRecord:
    return parse_portia_record(
        "dependency",
        "1",
        {
            "schema_version": "1",
            "record_type": "dependency",
            "module_id": "portia",
            "class_id": "class_a",
            "work_id": "sup_alpha",
            "dependency_id": dependency_id,
            "status": "active",
            "dependent": {
                "kind": "work",
                "work_kind": "support_process",
                "contract_version": "1",
            },
            "dependency": {
                "kind": "portia_record",
                "work_record_ref": {
                    "work_ref": support_work_ref().to_dict(),
                    "record_ref": {
                        "record_kind": "support_process_participant",
                        "record_id": target_id,
                        "contract_version": "1",
                    },
                },
            },
            "strength": strength,
            "applies_to": "current_use",
            "purpose": "workflow_prerequisite",
            "creation_source": {"type": "digital_entry"},
            "created_at": T6,
            "created_by": AGENT,
            "updated_at": T6,
            "updated_by": AGENT,
        },
    )


def _activate_participant(
    service: SupportProcessParticipantWorkflowService,
    participant_id: str,
    *,
    updated_at: str = T5,
) -> None:
    reference = support_process_participant_reference(
        support_work_ref(), participant_id,
    )
    prior = service.load_exact(reference)
    service.transition_lifecycle(
        reference,
        support_participant_record(
            participant_id, status="active", updated_at=updated_at,
        ),
        expected=prior.fingerprint,
        transition_id=f"lct_{participant_id}_active",
        reason_code="planning_confirmed",
        operation_id=f"op_{participant_id}_active",
    )


def _invalidate_participant(
    service: SupportProcessParticipantWorkflowService,
    participant_id: str,
) -> None:
    reference = support_process_participant_reference(
        support_work_ref(), participant_id,
    )
    prior = service.load_exact(reference)
    service.transition_lifecycle(
        reference,
        support_participant_record(
            participant_id, status="invalidated", updated_at=T15,
        ),
        expected=prior.fingerprint,
        transition_id=f"lct_{participant_id}_invalidated",
        reason_code="recording_error",
        operation_id=f"op_{participant_id}_invalidated",
    )


def _ready_root(
    tmp_path: Path,
    *,
    review_on: str | None = None,
    beta_active: bool = False,
    gamma_active: bool = False,
) -> tuple[
    SupportProcessWorkflowService,
    SupportProcessParticipantWorkflowService,
    StoredRecord,
]:
    root_service = SupportProcessWorkflowService(tmp_path)
    root = root_service.create(root_record(review_on=review_on))

    participant_service = SupportProcessParticipantWorkflowService(tmp_path)
    for participant_id, active in (
        ("spp_alpha", True),
        ("spp_beta", beta_active),
        ("spp_gamma", gamma_active),
    ):
        participant_service.create(
            support_work_ref(), support_participant_record(participant_id),
        )
        if active:
            _activate_participant(participant_service, participant_id)

    return root_service, participant_service, root


def _activate_root(
    service: SupportProcessWorkflowService,
    root: StoredRecord,
    *,
    review_on: str | None = None,
) -> None:
    service.transition_lifecycle(
        support_work_ref(),
        root_record(status="active", review_on=review_on, updated_at=T10),
        expected=root.fingerprint,
        transition_id="lct_root_active",
        reason_code="planning_confirmed",
        operation_id="op_root_active",
    )

start("support_process_and_recovery")
review_on = (datetime.now(timezone.utc).date() - timedelta(days=30)).isoformat()
service, participants, stored = _ready_root(root, review_on=review_on)
DependencyWorkflowService(root).create(support_work_ref(), dependency_record(
    dependency_id="dep_required_review", target_id="spp_beta",
))
_activate_root(service, stored, review_on=review_on)
# Check both support categories before adding a sixth category. The existing
# teacher renderer shows at most five per owner, sorted by category code.
support_expected = {
    "portia_follow_up_due": 1,
    "portia_follow_up_overdue": 1,
    "portia_review_incomplete": 1,
    "portia_support_process_dependency_attention": 1,
    "portia_support_process_review_overdue": 1,
}
known_operational_codes = {*support_expected, "portia_recovery_required"}

def assert_native_portia_counts(expected):
    result = native("portia", CLASS_ID)
    # Diagnostic is restricted to fixed reviewed codes and counts. No raw
    # owner text, work references, exception details or private identifiers.
    report = result.report
    actual = {}
    if report is not None:
        for summary in report.summaries:
            if summary.code in known_operational_codes:
                actual[summary.code] = summary.count
        print("PDS22_PORTIA_OPERATIONAL=" + json.dumps({
            "known_counts": actual,
            "summary_count": len(report.summaries),
            "notice_count": len(report.notices),
            "evaluated": result.code == "module_operations.evaluated",
        }, sort_keys=True), flush=True)
    else:
        print("PDS22_PORTIA_OPERATIONAL=no_report", flush=True)
    assert result.code == "module_operations.evaluated"
    assert report is not None
    assert not report.notices, "Portia operational report incomplete"
    assert len(report.summaries) == len(expected), "Portia category census"
    assert actual == expected, "Portia native operational counts"

before_support = snapshot(root)
assert_native_portia_counts(support_expected)
support_view = view(CLASS_ID, "6")
row_count(support_view, "Support Process reviews overdue")
row_count(support_view, "Support Process dependencies need review")
assert "Coverage: 1/6 modules evaluated (partial)" in support_view
assert snapshot(root) == before_support

# Released Portia prepared-operation witness, same target adaptation as
# tests/test_attention_operational_sources.py::_prepared_work_operation.
journal = json.loads(
    "{\"schema_version\":\"2\",\"record_type\":\"operation_journal\","
    "\"module_id\":\"portia\",\"operation_id\":\"op_create_actor\",\"o"
    "peration_kind\":\"create_record\",\"intent_digest\":\"11111111"
    "11111111111111111111111111111111111111111111111111111111"
    "\",\"scope\":\"workspace\",\"primary_target\":{\"kind\":\"actor_di"
    "rectory_record\",\"actor_directory_record_ref\":{\"kind\":\"ac"
    "tor\",\"actor_ref\":{\"actor_id\":\"actr_new\",\"contract_versio"
    "n\":\"1\"}}},\"affected_targets\":[],\"intent_facts\":[{\"name\":"
    "\"requested_record_kind\",\"kind\":\"token\",\"value\":\"actor\"}]"
    ",\"initiated_at\":\"2026-08-05T20:00:00-04:00\",\"initiated_b"
    "y\":{\"type\":\"local_operator\",\"display_label\":\"Synthetic t"
    "eacher\"},\"authorization_references\":[],\"journal_revision"
    "\":1,\"previous_journal_revision\":null,\"state\":\"prepared\","
    "\"preflight_snapshot_digest\":\"222222222222222222222222222"
    "2222222222222222222222222222222222222\",\"preflight_snapsh"
    "ot\":[{\"target\":{\"kind\":\"actor_directory_record\",\"actor_d"
    "irectory_record_ref\":{\"kind\":\"actor\",\"actor_ref\":{\"actor"
    "_id\":\"actr_new\",\"contract_version\":\"1\"}}},\"representatio"
    "n_role\":\"canonical_domain\",\"expected_state\":{\"presence\":"
    "\"must_be_absent\"},\"workspace_relative_path\":\"portia/acto"
    "rs/actr_new/actor.json\",\"contract_version\":\"1\",\"source_b"
    "asis\":\"canonical\",\"source_projection\":null,\"selected_sta"
    "te\":[],\"observed_at\":\"2026-08-05T20:00:01-04:00\"}],\"lock"
    "_set\":[{\"lock_id\":\"lock_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\",\"sequence\":1,\"lock_sco"
    "pe\":\"actor_directory_collection\",\"protected_target\":{\"ki"
    "nd\":\"actor_directory_collection\"},\"lock_path\":\"portia/lo"
    "cks/lock_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    "aaaaaaaaaaaaaaaaa.json\",\"disposition\":\"planned\",\"fingerp"
    "rint\":null,\"acquired_at\":null,\"released_at\":null},{\"lock"
    "_id\":\"lock_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
    "bbbbbbbbbbbbbbbbbbb\",\"sequence\":2,\"lock_scope\":\"actor_di"
    "rectory_record\",\"protected_target\":{\"kind\":\"actor_direct"
    "ory_record\",\"actor_directory_record_ref\":{\"kind\":\"actor\""
    ",\"actor_ref\":{\"actor_id\":\"actr_new\",\"contract_version\":\""
    "1\"}}},\"lock_path\":\"portia/locks/lock_bbbbbbbbbbbbbbbbbbb"
    "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb.json\",\"dis"
    "position\":\"planned\",\"fingerprint\":null,\"acquired_at\":nul"
    "l,\"released_at\":null},{\"lock_id\":\"lock_ccccccccccccccccc"
    "ccccccccccccccccccccccccccccccccccccccccccccccc\",\"sequen"
    "ce\":3,\"lock_scope\":\"operation\",\"protected_target\":{\"kind"
    "\":\"operation\",\"operation_ref\":{\"operation_id\":\"op_create"
    "_actor\"}},\"lock_path\":\"portia/locks/lock_ccccccccccccccc"
    "ccccccccccccccccccccccccccccccccccccccccccccccccc.json\","
    "\"disposition\":\"planned\",\"fingerprint\":null,\"acquired_at\""
    ":null,\"released_at\":null}],\"write_set\":[{\"step_id\":\"step"
    "_create_actor\",\"sequence\":1,\"phase\":\"canonical_gate\",\"ac"
    "tion\":\"exclusive_create\",\"target\":{\"kind\":\"actor_directo"
    "ry_record\",\"actor_directory_record_ref\":{\"kind\":\"actor\","
    "\"actor_ref\":{\"actor_id\":\"actr_new\",\"contract_version\":\"1"
    "\"}}},\"representation_role\":\"canonical_domain\",\"destinati"
    "on_path\":\"portia/actors/actr_new/actor.json\",\"preconditi"
    "on\":{\"presence\":\"must_be_absent\"},\"intended_result\":{\"co"
    "ntract_version\":\"1\",\"fingerprint\":{\"algorithm\":\"sha256\","
    "\"digest\":\"3333333333333333333333333333333333333333333333"
    "333333333333333333\",\"byte_length\":512},\"selected_state\":"
    "[{\"name\":\"status\",\"kind\":\"token\",\"value\":\"active\"}]},\"di"
    "sposition\":\"pending\",\"observed_result\":null,\"compensatio"
    "n_step_id\":null,\"reason_code\":null}],\"staged_artifacts\":"
    "[],\"commit_point\":{\"reached\":false,\"reached_at\":null},\"c"
    "ompensation_plan\":[{\"trigger_code\":\"canonical_create_par"
    "tial\",\"affected_steps\":[\"step_create_record\"],\"dispositi"
    "on\":\"quarantine\",\"required_authorization\":[],\"planned_ac"
    "tions\":[\"quarantine_artifact\"]}],\"recovery_plan\":[\"resum"
    "e\",\"abandon_preacceptance_artifacts\",\"require_manual_rev"
    "iew\"],\"partial_state\":{\"durability_assessment\":\"none\",\"a"
    "ccepted_steps\":[],\"verified_steps\":[],\"durable_unverifie"
    "d_steps\":[],\"indeterminate_steps\":[],\"remaining_canonica"
    "l_steps\":[\"step_create_actor\"],\"remaining_post_commit_st"
    "eps\":[],\"current_pointer_changes\":[],\"held_or_possible_l"
    "ocks\":[],\"quarantined_targets\":[],\"active_finding_keys\":"
    "[],\"recommended_disposition\":\"resume\"},\"created_at\":\"202"
    "6-08-05T20:00:02-04:00\",\"updated_at\":\"2026-08-05T20:00:0"
    "2-04:00\"}"
)
journal["primary_target"] = {"kind": "work", "work_ref": event_ref().to_dict()}
pointer = parse_portia_record("operation_current_pointer", "1", {
    "schema_version": "1", "record_type": "operation_current_pointer",
    "module_id": "portia", "operation_id": "op_create_actor", "journal_revision": 1,
})
OperationJournalStore(root).create(
    parse_portia_record("operation_journal", "2", journal), pointer,
)
before_operational = snapshot(root)
assert_native_portia_counts({
    **support_expected, "portia_recovery_required": 1,
})
operational = view(CLASS_ID, "6", browse="n\n")
row_count(operational, "Follow-Ups due")
row_count(operational, "Follow-Ups overdue")
row_count(operational, "Reviews incomplete")
row_count(operational, "Support Process dependencies need review")
row_count(operational, "Recovery inspection required")
row_count(operational, "Support Process reviews overdue")
assert "1 additional matching row(s) on later pages." in operational
assert "Page 2/2 — showing 6–6 of 6 matching rows." in operational
assert "Coverage: 1/6 modules evaluated (partial)" in operational
assert snapshot(root) == before_operational
assert "Vitrine: Attention not evaluated" in operational
done("support_process_and_recovery")

print("PDS22_RECEIPT=" + json.dumps({
    "architecture": sysconfig.get_platform(), "python": sys.version.split()[0],
    "versions": versions,
}), flush=True)
'''


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--architecture", required=True, choices=("win-amd64", "win-arm64")
    )
    args = parser.parse_args()
    compile(_CHILD, "<issue22-installed-child>", "exec")
    receipt = qualify(
        args.output, args.architecture,
        child_source=_CHILD, cases=CASES, marker_prefix="PDS22",
    )
    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0 if receipt["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
