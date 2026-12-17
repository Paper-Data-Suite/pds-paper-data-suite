"""Teacher-facing source witnesses; fictional minimized observations only."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest

from paper_data_suite.evergreen_local_registry import APPROVED_COMPONENTS
from paper_data_suite.module_attention_dashboard import (
    DashboardItem,
    DashboardObservation,
    DashboardOwnerRow,
    DashboardScope,
    DashboardSession,
    dashboard_page,
    filter_dashboard,
    mark_dashboard_stale,
    move_dashboard_page,
    resize_dashboard_page,
    resolve_dashboard_item,
    start_dashboard_session,
)
from paper_data_suite.module_attention_dashboard_view import _fit_page
from paper_data_suite.module_attention_guidance import _REVIEWED
from paper_data_suite.module_attention_label_policy import (
    _REVIEWED_LABELS,
    label_for_attention_category,
)
from paper_data_suite.module_attention_teacher_text import (
    details_lines,
    heading,
    overview_lines,
    wrapped,
)
from paper_data_suite.module_attention_teacher_vocabulary import (
    teacher_guidance,
    teacher_label,
)

OWNERS = ("scoreform", "quillan", "concord", "meridian", "portia")
CODES = {
    "scoreform": ("scoreform_results_registration_pending",),
    "quillan": ("quillan_minimum_requirements_pending",),
    "concord": ("concord_plan_prepare",),
    "meridian": ("meridian_reporting_snapshot_selection_pending",),
    "portia": (
        "portia_follow_up_due", "portia_follow_up_overdue",
        "portia_review_incomplete", "portia_support_process_dependency_attention",
        "portia_support_process_review_overdue",
    ),
}
NOTES = ":notes. Notes & Tasks"


def _session(
    root: Path, scenario: str, *, class_id: str = "lab_class_1",
) -> DashboardSession:
    owners = ("portia",) if scenario == "recovery" else OWNERS
    rows = []
    for app in APPROVED_COMPONENTS:
        if not app.launchable:
            continue
        owner = app.component_id
        selected = owner in owners
        codes = CODES.get(owner, ()) if selected and scenario != "empty" else ()
        if scenario == "recovery" and owner == "portia":
            codes = (*codes, "portia_recovery_required")
        if scenario == "mixed" and owner in {"quillan", "concord", "portia"}:
            codes = ()
        if scenario == "failure":
            codes = ()
        items = tuple(
            DashboardItem(
                owner, index, label_for_attention_category(owner, code),
                3 if owner == "quillan" else 1,
            )
            for index, code in enumerate(sorted(codes))
        )
        state = (
            "deferred" if owner == "vitrine"
            else "not_evaluated" if not selected
            else "evaluated_items" if items else "evaluated_empty"
        )
        notices = 0
        if scenario == "mixed" and owner == "meridian":
            state, notices = "evaluated_partial", 1
        if scenario == "mixed" and owner == "quillan":
            state = "custody_unqualified"
        if scenario == "failure" and selected:
            state = "provider_failed"
        rows.append(DashboardOwnerRow(
            owner, app.display_name, selected, state, items, notices,
        ))
    return start_dashboard_session(DashboardObservation(
        DashboardScope(root.resolve(), "2026-2027", class_id, owners),
        datetime(2026, 12, 16, 22, 54, tzinfo=timezone.utc), tuple(rows),
    ))


def _screens(
    session: DashboardSession, width: int, height: int,
    *, feedback: str = "",
) -> list[str]:
    session = _fit_page(session, width, height, notes=NOTES, feedback=feedback)
    result = []
    for index in range(dashboard_page(session).page_count):
        current = move_dashboard_page(session, index)
        page = dashboard_page(current)
        lines = wrapped([
            "Paper Data Suite", heading(current),
            *overview_lines(current, page, notes=NOTES, feedback=feedback),
            "Selection: ",
        ], width)
        assert len(lines) <= height
        assert max(map(len, lines)) <= width
        if not current.stale:
            assert all(
                resolve_dashboard_item(current, page, n) == item
                for n, item in enumerate(page.items, 1)
            )
        result.append("\n".join(lines))
    return result


@pytest.mark.parametrize(
    "scenario", ["empty", "positive", "mixed", "failure", "recovery"],
)
@pytest.mark.parametrize("width,height", [(80, 24), (120, 40)])
def test_actual_renderer_fits_terminal_and_keeps_commands(
    tmp_path: Path, scenario: str, width: int, height: int,
) -> None:
    screens = _screens(_session(tmp_path, scenario), width, height)
    for screen in screens:
        assert screen.count(NOTES) == 1
        assert "T. My Tasks" not in screen
        assert "M. Teacher Home" in screen
        assert "Q. Quit" in screen
        assert "R. Check again" in screen
        assert "Coverage:" not in screen and "owner count:" not in screen
        assert "N/P" not in screen and "B/M" not in screen
        assert str(tmp_path) not in screen
    if scenario == "empty":
        assert "No items reported for review." in screens[0]
        assert "Page " not in screens[0] and "F. Filter items" not in screens[0]
    if scenario == "mixed":
        assert "Incomplete: Meridian" in screens[0]
        assert "Could not check: Quillan" in screens[0]
    if scenario == "failure":
        assert "No current result." in screens[0]
        assert "No items reported for review." not in screens[0]


def test_stale_and_filtered_views_fit_without_action_replay(tmp_path: Path) -> None:
    session = _session(tmp_path, "positive")
    stale = mark_dashboard_stale(session)
    for screen in _screens(stale, 80, 24, feedback="Returned from Quillan."):
        assert "Results may be out of date." in screen
        assert "Returned from Quillan." in screen
        assert "O. Open" not in screen
        assert not any(
            line[:1].isdigit() and ". " in line[:4]
            for line in screen.splitlines()
        )
    filtered = filter_dashboard(session, owner="portia")
    assert "Application: Portia" in _screens(filtered, 80, 24)[0]
    empty = filter_dashboard(session, owner="vitrine")
    result = _screens(empty, 80, 24)[0]
    assert "No items match these filters." in result
    assert "C. Clear filters" in result
    assert "No items reported for review." not in result


def test_resize_keeps_every_item_and_invalidates_old_page(tmp_path: Path) -> None:
    session = _session(tmp_path, "recovery")
    old = dashboard_page(session)
    resized = resize_dashboard_page(session, 2)
    assert resolve_dashboard_item(resized, old, 1) is None
    seen = []
    for index in range(dashboard_page(resized).page_count):
        current = move_dashboard_page(resized, index)
        seen.extend(dashboard_page(current).items)
    assert len(seen) == len(set(seen)) == 6
    assert resized.observation is session.observation


def test_long_validated_text_is_not_truncated(tmp_path: Path) -> None:
    session = _session(tmp_path, "positive", class_id="a" * 64)
    fitted = _fit_page(session, 60, 24, notes=NOTES, feedback="")
    page = dashboard_page(fitted)
    lines = wrapped(["Paper Data Suite", heading(fitted),
                     *overview_lines(fitted, page, notes=NOTES)], 60)
    assert max(map(len, lines)) <= 60
    assert "a" * 64 in "".join(lines).replace(" ", "")
    assert "M. Teacher Home" in lines


def test_vocabulary_keeps_reviewed_policy_and_generic_privacy() -> None:
    assert len(_REVIEWED_LABELS) == len(_REVIEWED) == 72
    by_owner: dict[str, set[str]] = {}
    for key, label in _REVIEWED_LABELS.items():
        shown = teacher_label(label)
        assert shown != "Work to review in this application"
        seen = by_owner.setdefault(key[0], set())
        assert shown not in seen
        seen.add(shown)
        guide = _REVIEWED[key][1]
        assert teacher_guidance(guide, key[0]) != f"Review this item in {key[0]}."
    assert teacher_label("PRIVATE_CANARY") == "Work to review in this application"
    assert teacher_guidance("PRIVATE_CANARY", "Portia") == "Review this item in Portia."


def test_details_preserve_distinct_fixed_reasons(tmp_path: Path) -> None:
    lines = details_lines(_session(tmp_path, "mixed"))
    text = "\n".join(lines)
    assert "Installed application could not be verified" in text
    assert "Open Meridian from Teacher Home" in text
    assert "Not supported in this dashboard" in text


def test_emit_source_generated_screen_specimens(tmp_path: Path) -> None:
    """Run with -s to capture the actual source renderer, not mockups."""
    for scenario in ("empty", "positive", "mixed", "failure", "recovery"):
        for screen in _screens(_session(tmp_path, scenario), 80, 24):
            print(f"\n--- {scenario} ---\n{screen}")
    for screen in _screens(
        mark_dashboard_stale(_session(tmp_path, "positive")), 80, 24,
        feedback="Returned from Quillan.",
    ):
        print(f"\n--- stale ---\n{screen}")
