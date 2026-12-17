"""B2 scripted fictional journeys; no producer import or live workspace."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path

import pytest

from paper_data_suite import module_attention_teacher_workflow as workflow
from paper_data_suite.evergreen_local_registry import APPROVED_COMPONENTS
from paper_data_suite.module_attention_dashboard import (
    DashboardScope,
    build_dashboard_observation,
)
from paper_data_suite.module_attention_projection import (
    AttentionItem,
    AttentionModuleRow,
    AttentionProjection,
)

_CODES = (
    "portia_follow_up_due", "portia_follow_up_overdue",
    "portia_review_incomplete", "portia_recovery_required",
    "portia_support_process_dependency_attention",
    "portia_support_process_review_overdue",
)


def _result(
    root: Path, year: str, class_id: str, owners: tuple[str, ...],
    *, count: int = 1,
) -> workflow.AttentionRun:
    rows = []
    for component in APPROVED_COMPONENTS:
        if not component.launchable:
            continue
        owner = component.component_id
        row = AttentionModuleRow(
            owner, component.display_name, "not_evaluated",
            "declared_unvalidated", "valid",
        )
        if owner == "portia" and owner in owners:
            row = replace(row, state="evaluated_items", items=tuple(
                AttentionItem(owner, count, code, class_id, None, None)
                for code in _CODES
            ))
        elif owner in owners:
            row = replace(row, state="evaluated_empty")
        rows.append(row)
    scope = DashboardScope(root, year, class_id, owners)
    observation = build_dashboard_observation(
        scope=scope, observed_at=datetime(2026, 12, 13, tzinfo=timezone.utc),
        projection=AttentionProjection(
            tuple(rows), "partial", len(owners), 0, class_id,
        ),
        owner_states=tuple((owner, "evaluated") for owner in owners),
    )
    return workflow.AttentionRun("selected_evaluated", dashboard=observation)


def _journey(
    tmp_path: Path, commands: str, *, fail_refresh: bool = False,
    change_after_read: bool = False, malformed: bool = False,
) -> tuple[str, list[tuple[str, tuple[str, ...]]], bool]:
    output = StringIO()
    context = workflow.AttentionContext(
        tmp_path.resolve(), "2026-2027", ("fictional_a", "fictional_b"),
    )
    calls: list[tuple[str, tuple[str, ...]]] = []
    current = [context]

    def evaluate(
        root: Path, year: str, class_id: str, owners: tuple[str, ...],
    ) -> workflow.AttentionRun:
        calls.append((class_id, owners))
        if change_after_read:
            current[0] = replace(context, year="2027-2028")
        if fail_refresh and len(calls) > 1:
            return workflow.AttentionRun("unavailable")
        result = _result(root, year, class_id, owners, count=len(calls))
        if malformed:
            assert result.dashboard is not None
            rows = result.dashboard.rows
            result = replace(result, dashboard=replace(
                result.dashboard,
                rows=(replace(rows[0], name="PRIVATE_CANARY"), *rows[1:]),
            ))
        return result

    quit_home = workflow.run_manual_attention(
        input_stream=StringIO(commands), output=output,
        show_header=lambda title: output.write(title + "\n"),
        read_context=lambda: current[0], evaluate=evaluate,
    )
    return output.getvalue(), calls, quit_home


def test_six_category_rows_reachable_without_repeat_evaluation(
    tmp_path: Path,
) -> None:
    text, calls, quit_home = _journey(tmp_path, "1\n6\ne\nn\n1\nb\np\n\n")
    assert calls == [("fictional_a", ("portia",))]
    assert not quit_home
    assert "Portia checked." in text
    assert "Not checked: ScoreForm, Quillan, Concord, Meridian" in text
    assert "Page 1 of 2" in text
    assert "Page 2 of 2" in text
    assert "Overdue Support Process reviews (1 reported)" in text
    assert "Attention Needed — Review item" in text
    assert "Vitrine is not yet supported in Attention Needed." in text
    assert "portia_support_process_review_overdue" not in text
    assert str(tmp_path) not in text


def test_filter_and_reset_do_not_invoke_owner(tmp_path: Path) -> None:
    text, calls, _ = _journey(
        tmp_path, "1\n6\ne\nf\n1\n1\nc\nf\n2\nn\n1\nc\n\n",
    )
    assert len(calls) == 1
    assert "No items match these filters." in text
    assert "Application: ScoreForm" in text
    assert "Kind of work: Overdue Support Process reviews" in text
    assert "Overdue Support Process reviews (1 reported)" in text
    final = text.rsplit("Attention Needed — fictional_a | 2026-2027", 1)[1]
    assert "Kind of work:" not in final and "C. Clear filters" not in final


def test_state_filter_does_not_hide_coverage(tmp_path: Path) -> None:
    text, calls, _ = _journey(tmp_path, "1\n6\ne\nf\n3\n1\n\n")
    assert len(calls) == 1
    assert "Check status: Not checked" in text
    assert "No items match these filters." in text
    assert "Portia checked." in text
    assert "Not checked: ScoreForm, Quillan, Concord, Meridian" in text


def test_refresh_requires_new_confirmation_and_replaces_counts(
    tmp_path: Path,
) -> None:
    text, calls, _ = _journey(tmp_path, "1\n6\ne\nr\nb\nr\ne\n\n")
    assert calls == [("fictional_a", ("portia",))] * 2
    assert "Cancelled. No new check was started." in text
    assert "Follow-ups due (2 reported)" in text
    assert text.count("Checking classroom work in the selected applications...") == 2


def test_failed_refresh_is_stale_and_detail_refused(tmp_path: Path) -> None:
    text, calls, _ = _journey(
        tmp_path, "1\n6\ne\nr\ne\n1\n\n", fail_refresh=True,
    )
    assert len(calls) == 2
    assert "Results may be out of date." in text
    assert "Item unavailable or stale" in text
    assert "Attention Needed — Review item" not in text


def test_new_selection_requires_fresh_consent(tmp_path: Path) -> None:
    text, calls, _ = _journey(tmp_path, "1\n6\ne\ns\n2\n7\ne\n\n")
    assert calls == [
        ("fictional_a", ("portia",)),
        ("fictional_b", ("scoreform", "quillan", "concord", "meridian", "portia")),
    ]
    assert "Attention Needed — fictional_b | 2026-2027" in text
    assert "All five classroom applications checked." in text


@pytest.mark.parametrize("commands", [
    "1\n6\nb\n", "1\n6\nm\n", "1\n6\n:notes\n",
    "1\n6\n" + "x" * 40 + "e\n",
])
def test_cancel_or_overlong_input_never_evaluates(
    tmp_path: Path, commands: str,
) -> None:
    _, calls, _ = _journey(tmp_path, commands)
    assert calls == []


def test_scope_changed_after_read_discards_observation(tmp_path: Path) -> None:
    text, calls, _ = _journey(
        tmp_path, "1\n6\ne\n\n", change_after_read=True,
    )
    assert len(calls) == 1
    assert "No current result is available." in text
    assert "Follow-Ups due" not in text


def test_malformed_minimized_observation_is_not_rendered(tmp_path: Path) -> None:
    text, _, _ = _journey(tmp_path, "1\n6\ne\n\n", malformed=True)
    assert "PRIVATE_CANARY" not in text
    assert "No current result is available." in text


def test_quit_from_filter_value_does_not_evaluate_again(tmp_path: Path) -> None:
    _, calls, quit_home = _journey(tmp_path, "1\n6\ne\nf\n1\nq\n")
    assert len(calls) == 1
    assert quit_home


def test_scope_changes_before_consent_refuse_provider_call(tmp_path: Path) -> None:
    before = workflow.AttentionContext(
        tmp_path.resolve(), "2026-2027", ("fictional_a",),
    )
    after = replace(before, year="2027-2028")
    contexts = iter((before, after))
    calls: list[str] = []
    output = StringIO()

    def evaluate(
        root: Path, year: str, class_id: str, owners: tuple[str, ...],
    ) -> workflow.AttentionRun:
        calls.append(class_id)
        raise AssertionError("unexpected evaluation")

    workflow.run_manual_attention(
        input_stream=StringIO("1\n6\ne\n\n"), output=output,
        show_header=lambda title: output.write(title + "\n"),
        read_context=lambda: next(contexts), evaluate=evaluate,
    )
    assert not calls
    assert "Checking classroom work in the selected applications" not in output.getvalue()
