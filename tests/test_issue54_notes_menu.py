"""Suite #54: nonmutating local Notes admission boundary."""

from __future__ import annotations

from collections.abc import Callable
from enum import Enum
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from typing import cast

import pytest

from paper_data_suite.applications import ApplicationInventory
from paper_data_suite.evergreen_local_compatibility import LocalCompatibilityReport
from paper_data_suite.notes_tasks_menu import (
    inspect_notes_return_context,
    invoke_notes_menu,
)
from paper_data_suite.shared_teacher_menu import SharedMenuReturn
from paper_data_suite.teacher_experience_contracts import (
    CoreTeacherContractError,
    CoreTeacherContractObservation,
    NotesMenuInterface,
    NotesMenuObservation,
    observe_notes_menu,
)

TOKENS = frozenset({"notes.records.v1", "notes.menu.v1"})
COMMAND = "terminal.notes_command.v1"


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
    NOTES = "notes"
    ROSTER = "roster"


class Prompt(str, Enum):
    MENU_CHOICE = "menu_choice"


class Command(str, Enum):
    NOTES = "notes"


def _never(*args: object, **kwargs: object) -> object:
    pytest.fail("Admission must not invoke Core menus or parse input")


def _context() -> SimpleNamespace:
    return SimpleNamespace(
        SharedTeacherMenuRequest=object,
        SharedTeacherMenuResult=object,
        TeacherContextHint=object,
        TeacherMenuExit=Exit,
        TeacherDurability=Durability,
        TeacherChangeScope=Scope,
    )


def _compatibility(compatible: bool = True) -> LocalCompatibilityReport:
    def component(name: str) -> object:
        assert name == "core"
        return SimpleNamespace(locally_compatible=compatible)

    return cast(LocalCompatibilityReport, SimpleNamespace(for_component=component))


@pytest.mark.parametrize("tokens", [
    frozenset(), frozenset({COMMAND}),
    frozenset({"notes.records.v1"}), frozenset({"notes.menu.v1"}),
])
def test_incomplete_admission_never_imports_interfaces(tokens: frozenset[str]) -> None:
    result = observe_notes_menu(
        probe=lambda: CoreTeacherContractObservation(True, tokens, False, True),
        importer=_never,
        inspect_compatibility=lambda: _compatibility(),
    )
    assert not result.available
    assert not result.shortcut_available
    assert "required Notes capabilities" in result.reason


def test_precontract_and_unsupported_core_are_safe() -> None:
    def broken() -> CoreTeacherContractObservation:
        raise CoreTeacherContractError("private failure detail")

    result = observe_notes_menu(
        probe=lambda: CoreTeacherContractObservation(False, frozenset(), False, False),
        importer=_never,
    )
    assert not result.available
    assert "contract unavailable" in result.reason
    result = observe_notes_menu(probe=broken, importer=_never)
    assert not result.available
    assert "private" not in result.reason


@pytest.mark.parametrize("command_advertised", [True, False])
def test_numbered_entry_and_shortcut_are_distinct(command_advertised: bool) -> None:
    modules = {
        "pds_core.teacher_context": _context(),
        "pds_core.teacher_menus": SimpleNamespace(run_notes_tasks_menu=_never),
        "pds_core.teacher_commands": SimpleNamespace(
            PromptKind=Prompt, SharedTeacherCommand=Command,
            parse_shared_teacher_command=_never,
        ),
    }
    imported: list[str] = []

    def importer(name: str) -> object:
        imported.append(name)
        return modules[name]

    tokens = TOKENS | ({COMMAND} if command_advertised else set())
    result = observe_notes_menu(
        probe=lambda: CoreTeacherContractObservation(
            True, frozenset(tokens), False, command_advertised,
        ),
        importer=importer,
        inspect_compatibility=lambda: _compatibility(),
    )
    assert result.available
    assert result.shortcut_available is command_advertised
    expected = ["pds_core.teacher_context", "pds_core.teacher_menus"]
    if command_advertised:
        expected.append("pds_core.teacher_commands")
    assert imported == expected


def test_incompatible_installation_does_not_open_interfaces() -> None:
    result = observe_notes_menu(
        probe=lambda: CoreTeacherContractObservation(True, TOKENS, False, False),
        importer=_never,
        inspect_compatibility=lambda: _compatibility(False),
    )
    assert not result.available
    assert "not locally compatible" in result.reason


@pytest.mark.parametrize("missing", [
    "SharedTeacherMenuRequest", "SharedTeacherMenuResult", "TeacherContextHint",
    "TeacherMenuExit", "TeacherDurability", "TeacherChangeScope",
])
def test_broken_context_is_refused(missing: str) -> None:
    context = _context()
    delattr(context, missing)
    modules = {
        "pds_core.teacher_context": context,
        "pds_core.teacher_menus": SimpleNamespace(run_notes_tasks_menu=_never),
    }
    result = observe_notes_menu(
        probe=lambda: CoreTeacherContractObservation(True, TOKENS, False, False),
        importer=modules.__getitem__,
        inspect_compatibility=lambda: _compatibility(),
    )
    assert not result.available
    assert "broken Notes menu" in result.reason


def test_missing_menu_is_refused() -> None:
    modules = {
        "pds_core.teacher_context": _context(),
        "pds_core.teacher_menus": SimpleNamespace(),
    }
    result = observe_notes_menu(
        probe=lambda: CoreTeacherContractObservation(True, TOKENS, False, False),
        importer=modules.__getitem__,
        inspect_compatibility=lambda: _compatibility(),
    )
    assert not result.available
    assert not result.shortcut_available


def test_broken_shortcut_shape_does_not_admit_shortcut() -> None:
    modules = {
        "pds_core.teacher_context": _context(),
        "pds_core.teacher_menus": SimpleNamespace(run_notes_tasks_menu=_never),
        "pds_core.teacher_commands": SimpleNamespace(),
    }
    result = observe_notes_menu(
        probe=lambda: CoreTeacherContractObservation(
            True, TOKENS | {COMMAND}, False, True,
        ),
        importer=modules.__getitem__,
        inspect_compatibility=lambda: _compatibility(),
    )
    assert result.available
    assert not result.shortcut_available


class Terminal(StringIO):
    def isatty(self) -> bool:
        return True


class Request:
    def __init__(self, *, caller_application: str, return_token: str) -> None:
        assert caller_application == "Paper Data Suite"
        self.return_token = return_token


class Result:
    def __init__(self, token: str, exit_kind: Exit, durability: Durability) -> None:
        self.return_token = token
        self.exit = exit_kind
        self.durability = durability
        self.change_scopes: frozenset[Scope] = (
            frozenset() if durability is Durability.NO_CHANGE
            else frozenset({Scope.NOTES})
        )
        self.message = "Core returned safely."


def _interface_context() -> SimpleNamespace:
    context = _context()
    context.SharedTeacherMenuRequest = Request
    context.SharedTeacherMenuResult = Result
    return context


@pytest.mark.parametrize("exit_kind", list(Exit))
@pytest.mark.parametrize("durability", list(Durability))
def test_navigation_and_durability(exit_kind: Exit, durability: Durability) -> None:
    source, output = Terminal("literal input\n"), Terminal()

    def invoke(request: Request, **kwargs: object) -> Result:
        assert kwargs["read_line"] == source.readline
        assert kwargs["output"] is output
        assert kwargs["error_output"] is output
        assert kwargs["interactive"] is True
        return Result(request.return_token, exit_kind, durability)

    result = invoke_notes_menu(
        NotesMenuInterface(_interface_context(), invoke),
        input_stream=source, output=output, interactive=True,
    )
    assert result.invoked
    if exit_kind is Exit.UNAVAILABLE and durability is not Durability.NO_CHANGE:
        assert "Changes may have been made" in result.lines[1]
        return
    assert result.exit_kind == exit_kind.value
    assert result.quit_suite == (exit_kind is Exit.QUIT)
    if durability is not Durability.NO_CHANGE:
        assert "Durability: " + durability.value.replace("_", " ") in result.lines
        assert "Affected Core scopes: notes" in result.lines
    elif exit_kind in {Exit.BACK, Exit.MAIN_MENU, Exit.QUIT}:
        assert not result.lines
    else:
        assert "Durability: no change" in result.lines


@pytest.mark.parametrize("bad", [
    "token", "scope", "message", "exception", "interrupt", "shape",
])
def test_bad_receipt_is_uncertain_and_private(bad: str) -> None:
    calls: list[str] = []

    def invoke(request: Request, **kwargs: object) -> object:
        calls.append(request.return_token)
        if bad == "exception":
            raise OSError("private note text")
        if bad == "interrupt":
            raise KeyboardInterrupt
        if bad == "shape":
            return object()
        result = Result(request.return_token, Exit.BACK, Durability.COMMITTED)
        if bad == "token":
            result.return_token = "wrong"
        elif bad == "scope":
            result.change_scopes = frozenset({Scope.ROSTER})
        elif bad == "message":
            result.message = request.return_token
        return result

    outcome = invoke_notes_menu(
        NotesMenuInterface(_interface_context(), invoke),
        input_stream=Terminal(), output=Terminal(), interactive=True,
    )
    assert outcome.invoked
    assert "Changes may have been made" in outcome.lines[1]
    assert outcome.workspace_may_have_changed
    assert len(calls) == 1
    assert calls[0] not in " ".join(outcome.lines)
    assert "private note text" not in " ".join(outcome.lines)


def test_preinvocation_refusals_are_not_uncertain() -> None:
    interface = NotesMenuInterface(_interface_context(), _never)
    result = invoke_notes_menu(
        interface, input_stream=StringIO(), output=StringIO(), interactive=False,
    )
    assert not result.invoked
    context = _interface_context()
    context.SharedTeacherMenuRequest = object
    result = invoke_notes_menu(
        NotesMenuInterface(context, _never),
        input_stream=Terminal(), output=Terminal(), interactive=True,
    )
    assert not result.invoked
    assert "request could not be created" in result.lines[0]


def test_notes_refresh_needs_no_school_year(tmp_path: Path) -> None:
    selected = [tmp_path / "first"]
    seen: list[Path] = []

    def inspect() -> object:
        root = selected[0]
        seen.append(root)
        return SimpleNamespace(
            root=root, source="environment", exists=True, is_dir=True,
        )

    def importer(name: str) -> object:
        assert name == "pds_core.workspace"
        return SimpleNamespace(inspect_workspace_root=inspect)

    assert not inspect_notes_return_context(SharedMenuReturn(), importer=importer)
    selected[0] = tmp_path / "second"
    notices = inspect_notes_return_context(
        SharedMenuReturn(workspace_may_have_changed=True), importer=importer,
    )
    assert seen == [tmp_path / "first", tmp_path / "second"]
    assert "environment override" in notices[0]
    assert str(tmp_path) not in " ".join(notices)


def _run_home(
    choices: str,
    *,
    refresh: Callable[[SharedMenuReturn], tuple[str, ...]] = lambda outcome: (),
) -> tuple[int, str]:
    from paper_data_suite.teacher_home import run_teacher_home

    output = Terminal()
    code = run_teacher_home(
        input_stream=Terminal(choices), output=output,
        collect_inventory=lambda: ApplicationInventory(()),
        launch=lambda component: pytest.fail("unexpected launch"),
        doctor=lambda: pytest.fail("unexpected diagnosis"),
        show_help=lambda: pytest.fail("unexpected help"),
        observe_contract=lambda: CoreTeacherContractObservation(
            False, frozenset(), False, False,
        ),
        refresh_notes_context=refresh,
    )
    return code, output.getvalue()


def test_home_numbered_entry_rechecks_and_refreshes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from paper_data_suite import teacher_home

    calls: list[str] = []
    observations: list[bool] = []
    refreshes: list[SharedMenuReturn] = []

    def invoke(request: Request, **kwargs: object) -> Result:
        calls.append(request.return_token)
        durability = Durability.NO_CHANGE if len(calls) == 1 else Durability.COMMITTED
        return Result(request.return_token, Exit.BACK, durability)

    def observe(**kwargs: object) -> NotesMenuObservation:
        observations.append(True)
        return NotesMenuObservation(
            NotesMenuInterface(_interface_context(), invoke), "",
        )

    def refresh(outcome: SharedMenuReturn) -> tuple[str, ...]:
        refreshes.append(outcome)
        return ()

    monkeypatch.setattr(teacher_home, "observe_notes_menu", observe)
    code, text = _run_home("8\n8\n\nq\n", refresh=refresh)
    assert code == 0
    assert len(observations) == 5
    assert len(calls) == len(set(calls)) == len(refreshes) == 2
    assert not refreshes[0].lines
    assert "Notes & Tasks — available" in text
    assert "Notes & Tasks Result" in text
    assert "Durability: committed" in text
    assert all(token not in text for token in calls)


def test_home_no_invocation_without_selection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from paper_data_suite import teacher_home

    monkeypatch.setattr(
        teacher_home, "observe_notes_menu",
        lambda **kwargs: NotesMenuObservation(
            NotesMenuInterface(_interface_context(), _never), "",
        ),
    )
    code, text = _run_home("q\n")
    assert code == 0
    assert "Notes & Tasks — available" in text


def test_action_time_notes_capability_loss(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from paper_data_suite import teacher_home

    observations = iter((
        NotesMenuObservation(NotesMenuInterface(_interface_context(), _never), ""),
        NotesMenuObservation(None, "Notes capability changed."),
        NotesMenuObservation(None, "Notes capability changed."),
    ))
    monkeypatch.setattr(
        teacher_home, "observe_notes_menu", lambda **kwargs: next(observations),
    )
    code, text = _run_home("8\nb\nq\n")
    assert code == 0
    assert "Notes capability changed." in text
    assert "No note was opened or saved." in text


def test_committed_quit_is_not_discarded(monkeypatch: pytest.MonkeyPatch) -> None:
    from paper_data_suite import teacher_home

    def invoke(request: Request, **kwargs: object) -> Result:
        return Result(request.return_token, Exit.QUIT, Durability.COMMITTED)

    monkeypatch.setattr(
        teacher_home, "observe_notes_menu",
        lambda **kwargs: NotesMenuObservation(
            NotesMenuInterface(_interface_context(), invoke), "",
        ),
    )
    code, text = _run_home("8\n")
    assert code == 0
    assert "Durability: committed" in text
    assert "Leaving Paper Data Suite." in text
