"""Issue #53 first-batch interface and actual Home dispatch vectors."""

from __future__ import annotations

from enum import Enum
from io import StringIO
from pathlib import Path
from types import SimpleNamespace

import pytest

from paper_data_suite.applications import ApplicationInventory
from paper_data_suite.teacher_experience_contracts import (
    ClassroomMenuInterface,
    CoreTeacherContractObservation,
    observe_classroom_menu,
)
from paper_data_suite.teacher_home import run_teacher_home
from paper_data_suite.workspace_classroom_menu import (
    ClassroomReturn,
    inspect_classroom_return_context,
    invoke_classroom_menu,
)


class Terminal(StringIO):
    def isatty(self) -> bool:
        return True


class Exit(str, Enum):
    BACK = "back"
    MAIN_MENU = "main_menu"
    QUIT = "quit"
    CANCELLED = "cancelled"
    UNAVAILABLE = "unavailable"
    FAILED = "failed"


class Durability(str, Enum):
    NO_CHANGE = "no_change"
    COMMITTED = "committed"
    PARTIAL = "partial"
    INDETERMINATE = "indeterminate"


class Scope(str, Enum):
    ROSTER = "roster"
    WORKSPACE = "workspace"


class Request:
    def __init__(self, *, caller_application: str, return_token: str) -> None:
        assert caller_application == "Paper Data Suite"
        self.return_token = return_token


class Result:
    def __init__(self, token: str, exit_kind: Exit = Exit.BACK) -> None:
        self.return_token = token
        self.exit = exit_kind
        self.durability = Durability.NO_CHANGE
        self.change_scopes: frozenset[Scope] = frozenset()
        self.message = "Returned safely."


CONTEXT = SimpleNamespace(
    SharedTeacherMenuRequest=Request,
    SharedTeacherMenuResult=Result,
    TeacherMenuExit=Exit,
    TeacherDurability=Durability,
    TeacherChangeScope=Scope,
)
TOKENS = frozenset({"classroom.menu.v1", "classroom.roster_edits.v1"})


def probe() -> CoreTeacherContractObservation:
    return CoreTeacherContractObservation(True, TOKENS, False, False)


def test_observe_requires_both_capabilities() -> None:
    def refused() -> None:
        raise AssertionError("must not inspect unsupported interface")

    observed = observe_classroom_menu(
        probe=lambda: CoreTeacherContractObservation(
            True, frozenset({"classroom.menu.v1"}), False, False,
        ),
        importer=lambda name: refused(),
    )
    assert not observed.available
    assert "required classroom capabilities" in observed.reason


def test_noninteractive_adapter_never_calls_core() -> None:
    def refused(*args: object, **kwargs: object) -> object:
        raise AssertionError("must not invoke Core")

    result = invoke_classroom_menu(
        ClassroomMenuInterface(CONTEXT, refused),
        input_stream=StringIO(), output=StringIO(), interactive=False,
    )
    assert "interactive" in result.lines[0]


def test_home_calls_menu_only_on_selection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from paper_data_suite import teacher_home
    from paper_data_suite.teacher_experience_contracts import ClassroomMenuObservation

    calls: list[str] = []

    def invoke(request: Request, **kwargs: object) -> Result:
        assert kwargs["interactive"] is True
        calls.append(request.return_token)
        return Result(request.return_token)

    monkeypatch.setattr(
        teacher_home, "observe_classroom_menu",
        lambda **kwargs: ClassroomMenuObservation(
            ClassroomMenuInterface(CONTEXT, invoke), "",
        ),
    )
    output = Terminal()
    code = run_teacher_home(
        input_stream=Terminal("7\nq\n"), output=output,
        collect_inventory=lambda: ApplicationInventory(()),
        launch=lambda component: pytest.fail("unexpected launch"),
        doctor=lambda: pytest.fail("unexpected diagnosis"),
        show_help=lambda: pytest.fail("unexpected help"),
        observe_contract=probe,
        refresh_classroom_context=lambda outcome: (),
    )
    assert code == 0
    assert len(calls) == 1
    assert calls[0] not in output.getvalue()
    assert "Workspace & Classroom Management — available" in output.getvalue()
    assert output.getvalue().count("Teacher Home") >= 2


def test_invalid_return_token_preserves_uncertainty() -> None:
    result = invoke_classroom_menu(
        ClassroomMenuInterface(
            CONTEXT, lambda request, **kwargs: Result("incorrect"),
        ),
        input_stream=Terminal(), output=Terminal(), interactive=True,
    )
    assert "Changes may have been made" in result.lines[1]



@pytest.mark.parametrize("exit_kind", list(Exit))
@pytest.mark.parametrize("durability", list(Durability))
def test_exit_and_durability_are_orthogonal(
    exit_kind: Exit, durability: Durability,
) -> None:
    def invoke(request: Request, **kwargs: object) -> Result:
        result = Result(request.return_token, exit_kind)
        result.durability = durability
        if durability is not Durability.NO_CHANGE:
            result.change_scopes = frozenset({Scope.ROSTER})
        return result

    outcome = invoke_classroom_menu(
        ClassroomMenuInterface(CONTEXT, invoke),
        input_stream=Terminal(), output=Terminal(), interactive=True,
    )
    if exit_kind is Exit.UNAVAILABLE and durability is not Durability.NO_CHANGE:
        assert "Changes may have been made" in outcome.lines[1]
        return
    assert outcome.quit_suite == (exit_kind is Exit.QUIT)
    if durability is not Durability.NO_CHANGE:
        assert "Durability: " + durability.value.replace("_", " ") in outcome.lines
        assert "Affected Core scopes: roster" in outcome.lines
    elif exit_kind in {Exit.BACK, Exit.MAIN_MENU, Exit.QUIT}:
        assert not outcome.lines
    else:
        assert "Durability: no change" in outcome.lines


@pytest.mark.parametrize("bad", ["scope", "message", "exception", "interrupt"])
def test_invalid_or_interrupted_handoff_does_not_claim_rollback(bad: str) -> None:
    def invoke(request: Request, **kwargs: object) -> Result:
        if bad == "exception":
            raise OSError("private data")
        if bad == "interrupt":
            raise KeyboardInterrupt
        result = Result(request.return_token)
        if bad == "scope":
            result.change_scopes = frozenset({Scope.ROSTER})
        else:
            result.message = request.return_token
        return result

    outcome = invoke_classroom_menu(
        ClassroomMenuInterface(CONTEXT, invoke),
        input_stream=Terminal(), output=Terminal(), interactive=True,
    )
    assert "Changes may have been made" in outcome.lines[1]
    assert outcome.workspace_may_have_changed
    assert "private data" not in " ".join(outcome.lines)


def test_fresh_context_resolves_effective_workspace_each_time(tmp_path: Path) -> None:
    selected = [tmp_path / "first"]
    visited: list[Path] = []

    def inspect() -> object:
        return SimpleNamespace(
            root=selected[0], source="environment", exists=True, is_dir=True,
        )

    def year(root: Path) -> str | None:
        visited.append(root)
        return "2026-2027" if root.name == "first" else None

    modules = {
        "pds_core.workspace": SimpleNamespace(inspect_workspace_root=inspect),
        "pds_core.school_years": SimpleNamespace(get_active_school_year=year),
    }
    assert not inspect_classroom_return_context(
        ClassroomReturn(), importer=modules.__getitem__,
    )
    selected[0] = tmp_path / "second"
    lines = inspect_classroom_return_context(
        ClassroomReturn(workspace_may_have_changed=True),
        importer=modules.__getitem__,
    )
    assert visited == [tmp_path / "first", tmp_path / "second"]
    assert "environment override" in lines[0]
    assert "No active school year" in lines[1]
    assert str(tmp_path) not in " ".join(lines)


def test_home_refreshes_after_no_change_and_displays_committed_result(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from paper_data_suite import teacher_home
    from paper_data_suite.teacher_experience_contracts import ClassroomMenuObservation

    outcomes: list[ClassroomReturn] = []
    calls: list[str] = []

    def invoke(request: Request, **kwargs: object) -> Result:
        calls.append(request.return_token)
        result = Result(request.return_token)
        if len(calls) == 2:
            result.durability = Durability.COMMITTED
            result.change_scopes = frozenset({Scope.WORKSPACE})
        return result

    def refresh(outcome: ClassroomReturn) -> tuple[str, ...]:
        outcomes.append(outcome)
        return ()

    monkeypatch.setattr(
        teacher_home, "observe_classroom_menu",
        lambda **kwargs: ClassroomMenuObservation(
            ClassroomMenuInterface(CONTEXT, invoke), "",
        ),
    )
    output = Terminal()
    code = run_teacher_home(
        input_stream=Terminal("7\n7\n\nq\n"), output=output,
        collect_inventory=lambda: ApplicationInventory(()),
        launch=lambda component: pytest.fail("unexpected launch"),
        doctor=lambda: pytest.fail("unexpected diagnosis"),
        show_help=lambda: pytest.fail("unexpected help"),
        observe_contract=probe,
        refresh_classroom_context=refresh,
    )
    assert code == 0
    assert len(outcomes) == len(calls) == 2
    assert not outcomes[0].lines
    assert outcomes[1].workspace_may_have_changed
    assert "Durability: committed" in output.getvalue()
    assert "Classroom Management Result" in output.getvalue()


def test_action_time_capability_loss_never_invokes_core(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from paper_data_suite import teacher_home
    from paper_data_suite.teacher_experience_contracts import ClassroomMenuObservation

    def refused(*args: object, **kwargs: object) -> object:
        pytest.fail("Core must not be invoked after eligibility is lost")

    observations = iter((
        ClassroomMenuObservation(ClassroomMenuInterface(CONTEXT, refused), ""),
        ClassroomMenuObservation(None, "Core capability changed."),
        ClassroomMenuObservation(None, "Core capability changed."),
    ))
    monkeypatch.setattr(
        teacher_home, "observe_classroom_menu", lambda **kwargs: next(observations),
    )
    output = Terminal()
    code = run_teacher_home(
        input_stream=Terminal("7\nb\nq\n"), output=output,
        collect_inventory=lambda: ApplicationInventory(()),
        launch=lambda component: pytest.fail("unexpected launch"),
        doctor=lambda: pytest.fail("unexpected diagnosis"),
        show_help=lambda: pytest.fail("unexpected help"),
        observe_contract=probe,
    )
    assert code == 0
    assert "Core capability changed." in output.getvalue()
    assert "Workspace & Classroom Management — not yet available" in output.getvalue()
