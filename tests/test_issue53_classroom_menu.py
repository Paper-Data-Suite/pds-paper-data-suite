"""Issue #53 first-batch interface and actual Home dispatch vectors."""

from __future__ import annotations

from enum import Enum
from io import StringIO
from types import SimpleNamespace

import pytest

from paper_data_suite.applications import ApplicationInventory
from paper_data_suite.teacher_experience_contracts import (
    ClassroomMenuInterface,
    CoreTeacherContractObservation,
    observe_classroom_menu,
)
from paper_data_suite.teacher_home import run_teacher_home
from paper_data_suite.workspace_classroom_menu import invoke_classroom_menu


class Terminal(StringIO):
    def isatty(self) -> bool:
        return True


class Exit(str, Enum):
    BACK = "back"
    QUIT = "quit"


class Durability(str, Enum):
    NO_CHANGE = "no_change"
    COMMITTED = "committed"


class Scope(str, Enum):
    ROSTER = "roster"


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
