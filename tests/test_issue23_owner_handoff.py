"""C1 source-only owner guidance, guarded handoff and CLI privacy tests.

All contexts, application metadata, reports, and launcher callbacks are
fictional. No released owner is imported and no process is started.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path

import pytest
from pds_core.class_metadata import (
    create_class_metadata,
    write_class_metadata_for_class,
)
from pds_core.classes import ensure_class_folder
from pds_core.module_operations import (
    ModuleOperationsContractError,
    ModuleOwnerActionRef,
)
from pds_core.school_years import open_school_year
from pds_core.workspace import ensure_workspace_root

from paper_data_suite import cli
from paper_data_suite import module_attention_teacher_workflow as workflow
from paper_data_suite.application_launching import (
    ApplicationLaunchExecutionError,
    ApplicationLaunchResult,
)
from paper_data_suite.applications import (
    ApplicationInventory,
    ApplicationLaunchStatus,
    ApplicationObservation,
)
from paper_data_suite.evergreen_local_registry import APPROVED_COMPONENTS
from paper_data_suite.module_attention_dashboard import (
    DashboardScope,
    build_dashboard_observation,
)
from paper_data_suite.module_attention_guidance import (
    _REVIEWED,
    allowed_manual_guidance,
    reviewed_manual_guidance,
)
from paper_data_suite.module_attention_installed_custody import InstalledCustody
from paper_data_suite.module_attention_label_policy import (
    _REVIEWED_LABELS,
    label_for_attention_category,
)
from paper_data_suite.module_attention_projection import (
    AttentionItem,
    AttentionModuleRow,
    AttentionProjection,
)

from paper_data_suite.module_attention_teacher_vocabulary import teacher_guidance

_CASES = (
    ("1", "scoreform", "scoreform_scan_review", "open_scan_review",
     "Review returned-paper scans and incomplete attempts in ScoreForm."),
    ("2", "quillan", "quillan_needs_assembly", "open_review_queue",
     "Inspect the assignment review queue in Quillan."),
    ("3", "concord", "concord_plan_prepare", "open_activity_plan",
     "Inspect Activity planning in Concord."),
    ("5", "meridian", "meridian_evidence_review_pending", "open_new_evidence",
     "Inspect New Evidence in Meridian."),
    ("6", "portia", "portia_follow_up_due", "open_complete_follow_up",
     "Inspect Follow-Ups in Portia."),
)
_PRIVATE = "PRIVATE_CANARY_ACTION_OR_PATH"
_UNKNOWN_ACTION = "private_canary_unknown_action"


def test_malformed_action_identifier_rejected_by_core() -> None:
    with pytest.raises(ModuleOperationsContractError, match="lowercase"):
        ModuleOwnerActionRef(module_id="portia", action_id=_PRIVATE)


def test_exact_reviewed_taxonomy_and_nonexecuting_guidance() -> None:
    assert len(_REVIEWED) == 72
    assert set(_REVIEWED) == set(_REVIEWED_LABELS)
    assert len({(owner, action) for (owner, _), (action, _) in _REVIEWED.items()}) == 26
    for (owner, code), (action, expected) in _REVIEWED.items():
        label = label_for_attention_category(owner, code)
        assert reviewed_manual_guidance(
            owner, code, ModuleOwnerActionRef(module_id=owner, action_id=action),
        ) == expected
        assert allowed_manual_guidance(owner, label, expected)
        assert not allowed_manual_guidance(owner, label, _PRIVATE)
        assert reviewed_manual_guidance(owner, code, None) is None
        assert reviewed_manual_guidance(
            owner, code,
            ModuleOwnerActionRef(module_id=owner, action_id=_UNKNOWN_ACTION),
        ) is None
        assert reviewed_manual_guidance(
            owner, code, ModuleOwnerActionRef(module_id="vitrine", action_id=action),
        ) is None
    assert reviewed_manual_guidance("vitrine", "unknown", None) is None


def _run(
    tmp_path: Path, choice: str, owner: str, code: str, action: str,
    commands: str, *, fail_custody: bool = False, fail_launch: bool = False,
    change_at_guard: bool = False, change_on_return: bool = False,
    unknown_action: bool = False, change_membership_at_guard: bool = False,
) -> tuple[str, list[str], list[str], list[str], bool]:
    root = tmp_path.resolve()
    context = workflow.AttentionContext(root, "2026-2027", ("fictional_class",))
    current = [context]
    if change_membership_at_guard:
        ensure_workspace_root(root)
        open_school_year(
            root, context.year,
            opened_at=datetime(2026, 9, 8, tzinfo=timezone.utc),
        )
        ensure_class_folder(root, "fictional_class")
        write_class_metadata_for_class(root, create_class_metadata(
            "fictional_class", context.year,
            created_at=datetime(2026, 9, 8, tzinfo=timezone.utc),
        ))
    evaluated: list[str] = []
    custody_checks: list[str] = []
    launched: list[str] = []
    output = StringIO()

    def evaluate(
        selected_root: Path, year: str, class_id: str, owners: tuple[str, ...],
    ) -> workflow.AttentionRun:
        assert (selected_root, year, class_id, owners) == (
            root, context.year, "fictional_class", (owner,),
        )
        evaluated.append(owner)
        rows = tuple(
            AttentionModuleRow(
                component.component_id, component.display_name,
                "evaluated_items" if component.component_id == owner
                else "not_evaluated",
                "declared_unvalidated", "valid",
                items=(
                    AttentionItem(
                        owner, 1, code, class_id, None,
                        ModuleOwnerActionRef(
                            module_id=owner,
                            action_id=_UNKNOWN_ACTION if unknown_action else action,
                        ),
                    ),
                ) if component.component_id == owner else (),
            )
            for component in APPROVED_COMPONENTS if component.launchable
        )
        observation = build_dashboard_observation(
            scope=DashboardScope(root, year, class_id, owners),
            projection=AttentionProjection(rows, "partial", 1, 0, class_id),
            owner_states=((owner, "evaluated"),),
            observed_at=datetime(2026, 12, 13, tzinfo=timezone.utc),
        )
        return workflow.AttentionRun("selected_evaluated", dashboard=observation)

    def custody(_wheelhouse: Path, selected_owner: str) -> InstalledCustody:
        custody_checks.append(selected_owner)
        if change_at_guard:
            current[0] = replace(context, year="2027-2028")
        if change_membership_at_guard:
            write_class_metadata_for_class(root, create_class_metadata(
                "fictional_class", "2025-2026",
                created_at=datetime(2025, 9, 8, tzinfo=timezone.utc),
            ), overwrite=True)
        return InstalledCustody(
            "installed_payload_mismatch" if fail_custody
            else "installed_payload_matched",
            ("core", selected_owner),
        )

    def launch(selected_owner: str, guard: Callable[[], bool]) -> bool:
        if not guard():
            return False
        launched.append(selected_owner)
        if change_on_return:
            current[0] = replace(context, year="2027-2028")
        if fail_launch:
            raise RuntimeError(_PRIVATE)
        return True

    quit_home = workflow.run_manual_attention(
        input_stream=StringIO(f"1\n{choice}\ne\n" + commands), output=output,
        show_header=lambda title: output.write(title + "\n"),
        read_context=(
            workflow._current_context if change_membership_at_guard
            else lambda: current[0]
        ),
        evaluate=evaluate,
        owner_launch=launch, custody_reader=custody,
    )
    return output.getvalue(), evaluated, custody_checks, launched, quit_home


@pytest.mark.parametrize("choice,owner,code,action,guidance", _CASES)
def test_exact_owner_handoff_and_stale_return(
    tmp_path: Path, choice: str, owner: str, code: str, action: str, guidance: str,
) -> None:
    text, evaluated, checked, launched, quit_home = _run(
        tmp_path, choice, owner, code, action, "1\no\no\n1\n\n",
    )
    assert evaluated == checked == launched == [owner]
    assert not quit_home
    assert teacher_guidance(guidance, owner) in text
    assert "at its main menu?" in text
    assert "Results may be out of date." in text
    assert "Item unavailable or stale" in text
    assert "Returned from " in text
    assert "Application return" not in text
    assert action not in text and code not in text
    assert text.count("Attention Needed — Review item") == 1


@pytest.mark.parametrize("confirmation", ["b", "", "e", ":notes"])
def test_separate_launch_consent_is_required(
    tmp_path: Path, confirmation: str,
) -> None:
    choice, owner, code, action, _ = _CASES[4]
    text, evaluated, checked, launched, _ = _run(
        tmp_path, choice, owner, code, action, f"1\no\n{confirmation}\n\n",
    )
    assert evaluated == [owner]
    assert checked == launched == []
    assert "Cancelled. No application launched." in text
    assert "Results may be out of date." not in text


@pytest.mark.parametrize("failure", ["custody", "launch", "context", "return"])
def test_launch_failure_and_context_drift_fail_closed(
    tmp_path: Path, failure: str,
) -> None:
    choice, owner, code, action, _ = _CASES[4]
    commands = "1\no\nl\nq\n" if failure in {"context", "return"} else (
        "1\no\nl\n\n"
    )
    text, evaluated, checked, launched, _ = _run(
        tmp_path, choice, owner, code, action, commands,
        fail_custody=failure == "custody", fail_launch=failure == "launch",
        change_at_guard=failure == "context", change_on_return=failure == "return",
    )
    assert evaluated == checked == [owner]
    assert launched == ([owner] if failure in {"launch", "return"} else [])
    if failure in {"context", "return"}:
        assert "Prior observation discarded." in text
        assert text.count("Items to review (choose a number)") == 1
    else:
        assert "Results may be out of date." in text
    assert _PRIVATE not in text


def test_unknown_action_has_only_generic_manual_guidance(tmp_path: Path) -> None:
    choice, owner, code, action, guidance = _CASES[4]
    text, evaluated, checked, launched, _ = _run(
        tmp_path, choice, owner, code, action, "1\nb\n\n", unknown_action=True,
    )
    assert evaluated == [owner]
    assert checked == launched == []
    assert guidance not in text
    assert "Review this item in Portia." in text
    assert _UNKNOWN_ACTION not in text
    assert _PRIVATE not in text


def _application(tmp_path: Path) -> ApplicationObservation:
    return ApplicationObservation(
        component_id="portia", display_name="Portia", purpose="Synthetic",
        distribution="pds-portia", qualified_version="0.2.0",
        installed_version="0.2.0", console_script_name="portia",
        console_script_target="portia.cli:main",
        status=ApplicationLaunchStatus.AVAILABLE, reason=_PRIVATE,
        launcher_path=tmp_path / "synthetic_launcher",
    )


def test_existing_launcher_guard_after_inventory_before_process_and_mru(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    application = _application(tmp_path)
    events: list[str] = []

    def inventory(_manifest: object) -> ApplicationInventory:
        events.append("inventory")
        return ApplicationInventory((application,))

    def process(value: ApplicationObservation) -> ApplicationLaunchResult:
        events.append("process")
        assert value == application and value.launcher_path is not None
        return ApplicationLaunchResult("portia", "Portia", value.launcher_path, 0)

    def guard() -> bool:
        events.append("guard")
        return True

    monkeypatch.setattr(cli, "_resolved_inventory", inventory)
    monkeypatch.setattr(cli, "launch_application", process)
    monkeypatch.setattr(cli, "record_recent_component", lambda _: events.append("mru"))
    assert cli._run_launch("portia", quiet=True, before_start=lambda: False) == 1
    assert events == ["inventory"]
    events.clear()
    assert cli._run_launch("portia", quiet=True, before_start=guard) == 0
    assert events == ["inventory", "guard", "process", "mru"]
    assert _PRIVATE not in capsys.readouterr().err


def test_dashboard_quiet_failure_does_not_change_standalone_diagnostics(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    application = _application(tmp_path)
    monkeypatch.setattr(
        cli, "_resolved_inventory", lambda _: ApplicationInventory((application,)),
    )

    def fail(_value: ApplicationObservation) -> ApplicationLaunchResult:
        raise ApplicationLaunchExecutionError(_PRIVATE)

    monkeypatch.setattr(cli, "launch_application", fail)
    assert cli._run_launch("portia", quiet=True, before_start=lambda: True) == 1
    assert _PRIVATE not in capsys.readouterr().err
    assert cli._run_launch("portia") == 1
    assert _PRIVATE in capsys.readouterr().err


def test_new_ineligible_application_refuses_before_guard_or_process(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    application = replace(
        _application(tmp_path), status=ApplicationLaunchStatus.NOT_INSTALLED,
        launcher_path=None,
    )
    monkeypatch.setattr(
        cli, "_resolved_inventory", lambda _: ApplicationInventory((application,)),
    )
    monkeypatch.setattr(cli, "launch_application", lambda _: pytest.fail("process"))
    assert cli._run_launch(
        "portia", quiet=True, before_start=lambda: pytest.fail("guard"),
    ) == 1
    assert _PRIVATE not in capsys.readouterr().err


def test_core_class_metadata_drift_blocks_handoff(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PDS_WORKSPACE_ROOT", str(tmp_path.resolve()))
    choice, owner, code, action, _ = _CASES[4]
    text, evaluated, checked, launched, _ = _run(
        tmp_path, choice, owner, code, action, "1\no\nl\nq\n",
        change_membership_at_guard=True,
    )
    assert evaluated == checked == [owner]
    assert launched == []
    assert "Prior observation discarded." in text
