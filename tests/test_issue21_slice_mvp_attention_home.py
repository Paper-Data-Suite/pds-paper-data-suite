"""Suite #21 MVP: teacher-selected Attention Needed manual view.

Synthetic-only testing; never imports a released optional producer, never
reads a teacher's actual classroom or invokes a native owner action.
"""

from __future__ import annotations

from datetime import datetime, timezone
from io import StringIO
from pathlib import Path

import pytest
from pds_core.class_metadata import (
    create_class_metadata,
    write_class_metadata_for_class,
)
from pds_core.classes import ensure_class_folder
from pds_core.school_years import open_school_year
from pds_core.workspace import ensure_workspace_root

from paper_data_suite import module_attention_teacher_workflow as workflow
from paper_data_suite.evergreen_local_registry import APPROVED_COMPONENTS
from paper_data_suite.module_attention_rendering import (
    AttentionDisplay,
    AttentionDisplayRow,
)
from paper_data_suite.teacher_home import run_teacher_home


class TTY(StringIO):
    def isatty(self) -> bool:
        return True


def _context(tmp_path: Path) -> workflow.AttentionContext:
    return workflow.AttentionContext(
        tmp_path.resolve(), "2026-2027", ("english_12", "english_10")
    )


def _display(evaluated: tuple[str, ...]) -> AttentionDisplay:
    approved = tuple(item for item in APPROVED_COMPONENTS if item.launchable)
    return AttentionDisplay(
        rows=tuple(
            AttentionDisplayRow(
                module_id=item.component_id,
                display_name=item.display_name,
                state=(
                    "evaluated_empty"
                    if item.component_id in evaluated else "not_evaluated"
                ),
                selected=True,
                reported_items=0,
                matching_items=0,
                hidden_matching_items=0,
                items=(),
                notice_count=0,
            )
            for item in approved
        ),
        coverage="partial" if evaluated else "none_evaluated",
        evaluated_modules=len(evaluated),
        module_filtered=False,
        class_filtered=False,
        code_filtered=False,
    )


def _header(output: TTY, name: str) -> None:
    output.write(name + "\n")


def _run(
    tmp_path: Path,
    input_text: str,
    *,
    result: workflow.AttentionRun | None = None,
) -> tuple[str, list[tuple[Path, str, str, tuple[str, ...]]], bool]:
    output = TTY()
    calls: list[tuple[Path, str, str, tuple[str, ...]]] = []

    def fake_evaluate(
        root: Path, year: str, class_id: str, owners: tuple[str, ...]
    ) -> workflow.AttentionRun:
        calls.append((root, year, class_id, owners))
        return result or workflow.AttentionRun("selected_evaluated", _display(owners))

    quit_home = workflow.run_manual_attention(
        input_stream=TTY(input_text),
        output=output,
        show_header=lambda name: _header(output, name),
        read_context=lambda: _context(tmp_path),
        evaluate=fake_evaluate,
    )
    return output.getvalue(), calls, quit_home


def test_class_and_single_owner_confirmed_produces_useful_six_row_view(
    tmp_path: Path,
) -> None:
    text, calls, quit_home = _run(tmp_path, "1\n1\ne\n\n")
    assert not quit_home
    assert len(calls) == 1
    assert calls[0] == (tmp_path.resolve(), "2026-2027", "english_12", ("scoreform",))
    assert "ATTENTION — read-only module reports" in text
    assert "Coverage: 1/6 modules evaluated (partial)" in text
    assert "ScoreForm: Evaluated: no items reported" in text
    assert "Quillan: Attention not evaluated" in text
    assert "Portia: Attention not evaluated" in text
    assert "no actions executed" in text


def test_report_remains_visible_until_explicit_navigation(
    tmp_path: Path,
) -> None:
    view, calls, exit_requested = _run(tmp_path, "1\n1\ne\nq\n")
    assert len(calls) == 1
    assert exit_requested
    # The confirmation screen now also offers Quit. Check the result screen
    # itself, not the first occurrence of a navigation command in the journey.
    assert view.count("Attention Needed — Results") == 1
    confirmation, results = view.split("Attention Needed — Results", 1)
    assert "Attention Needed — Check classroom work" in confirmation
    assert "Coverage: 1/6 modules evaluated" in results
    navigation = "M. Teacher Home\nQ. Quit"
    assert results.count(navigation) == 1
    assert results.index("Coverage:") < results.index(navigation)
    assert results.endswith("Selection: ")


def test_enter_after_results_returns_to_home(
    tmp_path: Path,
) -> None:
    _, calls, exit_requested = _run(tmp_path, "1\n1\ne\n\n")
    assert len(calls) == 1
    assert not exit_requested


def test_attention_stages_have_separate_screen_headers(
    tmp_path: Path,
) -> None:
    view, _, _ = _run(tmp_path, "1\n4\ne\n\n")
    assert view.index("Attention Needed") < view.index(
        "Attention Needed — Choose applications"
    ) < view.index("Attention Needed — Check classroom work") < view.index(
        "Attention Needed — Results"
    )


def test_all_three_are_selected_once_not_six(
    tmp_path: Path,
) -> None:
    text, calls, _ = _run(tmp_path, "2\n4\ne\n\n")
    assert len(calls) == 1
    assert calls[0][2:] == ("english_10", ("scoreform", "quillan", "concord"))
    assert "Coverage: 3/6 modules evaluated (partial)" in text
    assert "Vitrine: Attention not evaluated" in text


@pytest.mark.parametrize(
    "commands",
    [
        "b\n", "0\n", "bad\n", "1\nb\n", "1\n0\n",
        "1\n1\n", "1\n1\nb\n", "1\n1\ny\n",
        "1\n1\n \n", "1\n1\nECHO\n", "999\n",
    ],
)
def test_no_explicit_e_confirmation_means_no_provider_call(
    tmp_path: Path, commands: str,
) -> None:
    text, calls, _ = _run(tmp_path, commands)
    assert calls == []
    assert "ATTENTION — read-only module reports" not in text


def test_partial_unavailable_is_not_presented_as_no_work(
    tmp_path: Path,
) -> None:
    text, calls, _ = _run(
        tmp_path, "1\n2\ne\n\n",
        result=workflow.AttentionRun("selected_partial", _display(())),
    )
    assert len(calls) == 1
    assert "Coverage: 0/6 modules evaluated (none_evaluated)" in text
    assert "Evaluation was partial" in text


def test_partial_released_providers_give_safe_actionable_reasons(
    tmp_path: Path,
) -> None:
    result = workflow.AttentionRun(
        "selected_partial",
        _display(("concord",)),
        (
            ("scoreform", "evaluation_unavailable"),
            ("quillan", "provider_failed"),
            ("concord", "evaluated"),
        ),
    )
    text, calls, _ = _run(tmp_path, "1\n4\ne\n\n", result=result)
    assert len(calls) == 1
    assert "Coverage: 1/6 modules evaluated (partial)" in text
    assert "Selected-module details:" in text
    assert "ScoreForm: provider could not evaluate this class" in text
    assert "Quillan: provider failed during evaluation" in text
    assert "status remains unknown" in text
    assert "Concord: evaluated" not in text
    assert "Concord: Evaluated: no items reported" in text


def test_provider_codes_are_allowlisted_not_echoed(
    tmp_path: Path,
) -> None:
    result = workflow.AttentionRun(
        "selected_partial",
        _display(()),
        (
            ("scoreform", "PRIVATE_STUDENT_NAME"),
            ("private_name", "provider_failed"),
            ("quillan", "custody_unqualified"),
            ("quillan", "provider_failed"),
        ),
    )
    text, _, _ = _run(tmp_path, "1\n4\ne\n\n", result=result)
    assert "PRIVATE_STUDENT_NAME" not in text
    assert "private_name" not in text
    assert "Quillan: installed release not verified" in text
    assert "Quillan: provider failed" not in text
    assert "ScoreForm: installed" not in text


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("metadata_unqualified", "registration not qualified"),
        ("diagnosis_unqualified", "provider failed compatibility checks"),
        ("capability_absent", "provider has no attention capability"),
        ("scope_changed", "selected classroom context changed"),
        ("result_invalid", "provider returned an invalid result"),
        ("evaluated_partial", "provider reported incomplete evaluation"),
    ],
)
def test_owner_failures_get_fixed_nonprivate_explanations(
    tmp_path: Path, code: str, expected: str,
) -> None:
    result = workflow.AttentionRun(
        "selected_partial", _display(()), (("scoreform", code),)
    )
    text, _, _ = _run(tmp_path, "1\n1\ne\n\n", result=result)
    assert "ScoreForm: " + expected in text
    assert "status remains unknown" in text


def test_unavailable_installation_has_actionable_status_not_empty(
    tmp_path: Path,
) -> None:
    text, calls, _ = _run(
        tmp_path, "1\n4\ne\n\n", result=workflow.AttentionRun("scope_refused")
    )
    assert len(calls) == 1
    assert "Classroom work could not be checked" in text
    assert "No current result is available." in text


def test_bad_renderer_does_not_show_raw_private_exception(
    tmp_path: Path,
) -> None:
    output = TTY()
    called: list[str] = []

    def bad_evaluator(
        root: Path, year: str, class_id: str, owners: tuple[str, ...]
    ) -> workflow.AttentionRun:
        called.append("called")
        raise RuntimeError("PRIVATE_STUDENT_NAME")

    workflow.run_manual_attention(
        input_stream=TTY("1\n1\ne\n\n"),
        output=output,
        show_header=lambda name: _header(output, name),
        read_context=lambda: _context(tmp_path),
        evaluate=bad_evaluator,
    )
    assert called == ["called"]
    assert "PRIVATE_STUDENT_NAME" not in output.getvalue()
    assert "Classroom work could not be checked" in output.getvalue()


def test_readonly_context_finds_existing_core_classes_without_rosters(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "synthetic_workspace"
    ensure_workspace_root(root)
    open_school_year(
        root, "2026-2027", opened_at=datetime(2026, 9, 8, tzinfo=timezone.utc)
    )
    for class_id in ("english_12", "english_10"):
        ensure_class_folder(root, class_id)
        write_class_metadata_for_class(root, create_class_metadata(
            class_id, "2026-2027",
            created_at=datetime(2026, 9, 8, tzinfo=timezone.utc),
        ))
    monkeypatch.setattr(workflow, "resolve_workspace_root", lambda: root)
    context = workflow._current_context()
    assert context is not None
    assert context.classes == ("english_10", "english_12")
    assert context.year == "2026-2027"
    assert not (root / "classes" / "english_12" / "roster.csv").exists()


def test_home_option_10_is_lazy_and_continues_to_home(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import paper_data_suite.module_attention_teacher_workflow as manual
    from paper_data_suite.applications import ApplicationInventory
    from paper_data_suite.teacher_experience_contracts import (
        CoreTeacherContractObservation,
    )

    calls: list[str] = []

    def fake_manual(**kwargs: object) -> bool:
        calls.append("manual")
        return False

    monkeypatch.setattr(manual, "run_manual_attention", fake_manual)
    output = TTY()
    code = run_teacher_home(
        input_stream=TTY("10\nq\n"),
        output=output,
        collect_inventory=lambda: ApplicationInventory(()),
        launch=lambda _: 0,
        doctor=lambda: 0,
        show_help=lambda: None,
        recent=lambda: (),
        observe_contract=lambda: CoreTeacherContractObservation(
            False, frozenset(), False, False
        ),
    )
    assert code == 0
    assert calls == ["manual"]
    assert "Attention Needed — review classroom work" in output.getvalue()


def test_home_without_option_10_never_imports_attention_worker(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import paper_data_suite.module_attention_teacher_workflow as manual
    from paper_data_suite.applications import ApplicationInventory
    from paper_data_suite.teacher_experience_contracts import (
        CoreTeacherContractObservation,
    )

    def forbidden(**kwargs: object) -> bool:
        raise AssertionError("attention cannot start on home entry")

    monkeypatch.setattr(manual, "run_manual_attention", forbidden)
    output = TTY()
    code = run_teacher_home(
        input_stream=TTY("q\n"),
        output=output,
        collect_inventory=lambda: ApplicationInventory(()),
        launch=lambda _: 0,
        doctor=lambda: 0,
        show_help=lambda: None,
        recent=lambda: (),
        observe_contract=lambda: CoreTeacherContractObservation(
            False, frozenset(), False, False
        ),
    )
    assert code == 0


@pytest.mark.parametrize(
    ("choice", "owners"),
    [
        ("5", ("meridian",)),
        ("6", ("portia",)),
        ("7", ("scoreform", "quillan", "concord", "meridian", "portia")),
    ],
)
def test_issue22_new_class_owner_choices(
    tmp_path: Path, choice: str, owners: tuple[str, ...],
) -> None:
    text, calls, quit_home = _run(tmp_path, f"1\n{choice}\ne\n\n")
    assert not quit_home
    assert calls == [(tmp_path.resolve(), "2026-2027", "english_12", owners)]
    assert f"Coverage: {len(owners)}/6 modules evaluated (partial)" in text
    assert "Vitrine is not yet supported in Attention Needed." in text
    assert "Vitrine: Attention not evaluated" in text
    _, cancelled, _ = _run(tmp_path, f"1\n{choice}\nb\n")
    assert cancelled == []


def test_current_context_uses_active_year_metadata_and_switches(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path.resolve() / "fictional_workspace"
    ensure_workspace_root(root)
    for class_id, year in (("class_old", "2025-2026"), ("class_new", "2026-2027")):
        ensure_class_folder(root, class_id)
        write_class_metadata_for_class(root, create_class_metadata(
            class_id, year, created_at=datetime(2025, 9, 8, tzinfo=timezone.utc),
        ))
    ensure_class_folder(root, "class_unverified")
    monkeypatch.setattr(workflow, "resolve_workspace_root", lambda: root)
    open_school_year(
        root, "2025-2026", opened_at=datetime(2025, 9, 8, tzinfo=timezone.utc),
    )
    assert workflow._current_context() == workflow.AttentionContext(
        root, "2025-2026", ("class_old",), True,
    )
    open_school_year(
        root, "2026-2027", opened_at=datetime(2026, 9, 8, tzinfo=timezone.utc),
        overwrite=True,
    )
    assert workflow._current_context() == workflow.AttentionContext(
        root, "2026-2027", ("class_new",), True,
    )
    output = TTY()
    assert not workflow.run_manual_attention(
        input_stream=TTY("b\n"), output=output,
        show_header=lambda name: _header(output, name),
        evaluate=lambda *_: pytest.fail("no evaluation before consent"),
    )
    view = output.getvalue()
    assert "class_new" in view
    assert "class_old" not in view and "class_unverified" not in view
    assert "school year could not be confirmed" in view


def test_no_verified_classes_explained_without_evaluation(
    tmp_path: Path,
) -> None:
    output = TTY()
    assert not workflow.run_manual_attention(
        input_stream=TTY("1\n"), output=output,
        show_header=lambda name: _header(output, name),
        read_context=lambda: workflow.AttentionContext(
            tmp_path.resolve(), "2026-2027", (), True,
        ),
        evaluate=lambda *_: pytest.fail("no eligible class"),
    )
    assert "No classes are available for this school year" in output.getvalue()
