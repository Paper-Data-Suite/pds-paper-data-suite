"""Suite #54: admission, receipt, context and prompt-scoped Notes journeys."""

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


_SAFE_PROMPTS = [
    ("", "Teacher Home"),
    ("h\n", "Teacher Home Help"),
    ("11\n", "Recent Applications"),
    ("12\n", "Help & Diagnostics"),
]


def _shortcut_observation(
    invoke: Callable[..., object],
    parsed: list[str],
) -> NotesMenuObservation:
    def parse(
        value: str, *, prompt_kind: Prompt, interactive: bool, allow_notes: bool,
    ) -> Command | None:
        assert prompt_kind is Prompt.MENU_CHOICE
        assert interactive is True
        assert allow_notes is True
        parsed.append(value)
        return Command.NOTES if value.strip().casefold() == ":notes" else None

    return NotesMenuObservation(
        NotesMenuInterface(
            _interface_context(), invoke,
            SimpleNamespace(
                PromptKind=Prompt, SharedTeacherCommand=Command,
                parse_shared_teacher_command=parse,
            ),
        ),
        "",
    )


def _drive_shortcuts(
    choices: str,
    *,
    recent: Callable[[], tuple[str, ...]] = lambda: (),
    collect: Callable[[], ApplicationInventory] = lambda: ApplicationInventory(()),
    doctor: Callable[[], int] = lambda: pytest.fail("unexpected doctor"),
    terminal: bool = True,
) -> tuple[int, str]:
    from paper_data_suite.teacher_home import run_teacher_home

    output = Terminal() if terminal else StringIO()
    source = Terminal(choices) if terminal else StringIO(choices)
    code = run_teacher_home(
        input_stream=source, output=output,
        collect_inventory=collect, recent=recent,
        launch=lambda component: pytest.fail("unexpected launch"),
        doctor=doctor, show_help=lambda: pytest.fail("unexpected help"),
        observe_contract=lambda: CoreTeacherContractObservation(
            False, frozenset(), False, False,
        ),
        refresh_notes_context=lambda outcome: (),
    )
    return code, output.getvalue()


@pytest.mark.parametrize(("prefix", "title"), _SAFE_PROMPTS)
@pytest.mark.parametrize("exit_kind", [Exit.BACK, Exit.MAIN_MENU, Exit.QUIT])
def test_safe_shortcut_navigation(
    monkeypatch: pytest.MonkeyPatch, prefix: str, title: str, exit_kind: Exit,
) -> None:
    from paper_data_suite import teacher_home

    parsed: list[str] = []
    calls: list[str] = []

    def invoke(request: Request, **kwargs: object) -> Result:
        calls.append(request.return_token)
        return Result(request.return_token, exit_kind, Durability.NO_CHANGE)

    monkeypatch.setattr(
        teacher_home, "observe_notes_menu",
        lambda **kwargs: _shortcut_observation(invoke, parsed),
    )
    code, output = _drive_shortcuts(prefix + "  :NoTeS  \nq\n")
    assert code == 0
    assert parsed == ["  :NoTeS  \n"]
    assert len(calls) == 1
    assert calls[0] not in output
    assert ":notes — Open Notes & Tasks" in output
    screens = output.count("Paper Data Suite\n" + title + "\n")
    if exit_kind is Exit.BACK:
        assert screens == 2
    elif prefix:
        assert screens == 1
        assert output.count("Paper Data Suite\nTeacher Home\n") == (
            2 if exit_kind is Exit.MAIN_MENU else 1
        )


@pytest.mark.parametrize(("prefix", "title"), _SAFE_PROMPTS)
def test_unavailable_shortcut_stays_at_caller(
    monkeypatch: pytest.MonkeyPatch, prefix: str, title: str,
) -> None:
    from paper_data_suite import teacher_home

    monkeypatch.setattr(
        teacher_home, "observe_notes_menu",
        lambda **kwargs: NotesMenuObservation(None, "Synthetic capability refusal."),
    )
    code, output = _drive_shortcuts(prefix + ":notes\nq\n")
    assert code == 0
    assert "Notes shortcut unavailable. Synthetic capability refusal." in output
    assert ":notes — Open Notes & Tasks" not in output
    assert output.count("Paper Data Suite\n" + title + "\n") == 2


def test_recent_back_reconstructs_history_and_inventory(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from paper_data_suite import teacher_home

    parsed: list[str] = []
    inventory_reads: list[bool] = []
    history_reads: list[bool] = []

    def collect() -> ApplicationInventory:
        inventory_reads.append(True)
        return ApplicationInventory(())

    def recent() -> tuple[str, ...]:
        history_reads.append(True)
        return ("scoreform",) if len(history_reads) == 1 else ("quillan",)

    def invoke(request: Request, **kwargs: object) -> Result:
        return Result(request.return_token, Exit.BACK, Durability.NO_CHANGE)

    monkeypatch.setattr(
        teacher_home, "observe_notes_menu",
        lambda **kwargs: _shortcut_observation(invoke, parsed),
    )
    code, output = _drive_shortcuts("11\n:notes\nq\n", recent=recent, collect=collect)
    assert code == 0
    # Home observation, fresh Recent entry, then fresh Notes return.
    assert len(inventory_reads) == 3
    assert len(history_reads) == 2
    sections = output.split("Paper Data Suite\nRecent Applications\n")
    assert len(sections) == 3
    assert "1. ScoreForm" in sections[1]
    assert "1. Quillan" in sections[2]
    assert "1. ScoreForm" not in sections[2]


def test_result_pause_is_not_a_notes_prompt(monkeypatch: pytest.MonkeyPatch) -> None:
    from paper_data_suite import teacher_home

    parsed: list[str] = []
    calls: list[str] = []

    def doctor() -> int:
        calls.append("doctor")
        return 0

    monkeypatch.setattr(
        teacher_home, "observe_notes_menu",
        lambda **kwargs: _shortcut_observation(_never, parsed),
    )
    code, output = _drive_shortcuts("12\n1\n:notes\n\nq\n", doctor=doctor)
    assert code == 0
    assert calls == ["doctor"]
    assert parsed == []
    assert "Choose Enter, B, M, or Q." in output


def test_notes_result_pause_preserves_receipt_destination(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from paper_data_suite import teacher_home

    parsed: list[str] = []

    def invoke(request: Request, **kwargs: object) -> Result:
        return Result(request.return_token, Exit.MAIN_MENU, Durability.COMMITTED)

    monkeypatch.setattr(
        teacher_home, "observe_notes_menu",
        lambda **kwargs: _shortcut_observation(invoke, parsed),
    )
    code, output = _drive_shortcuts("h\n:notes\n:notes\nb\nq\n")
    assert code == 0
    assert len(parsed) == 1
    assert "Durability: committed" in output
    assert "Choose Enter, B, M, or Q." in output
    assert output.count("Paper Data Suite\nTeacher Home Help\n") == 1
    assert output.count("Paper Data Suite\nTeacher Home\n") == 2


@pytest.mark.parametrize("terminal", [True, False])
def test_similar_strings_and_redirected_input_do_not_dispatch(
    monkeypatch: pytest.MonkeyPatch, terminal: bool,
) -> None:
    from paper_data_suite import teacher_home

    parsed: list[str] = []
    monkeypatch.setattr(
        teacher_home, "observe_notes_menu",
        lambda **kwargs: _shortcut_observation(_never, parsed),
    )
    choices = ":note\n:notes extra\ntext :notes\n"
    if not terminal:
        choices += ":notes\n"
    code, output = _drive_shortcuts(choices + "q\n", terminal=terminal)
    assert code == 0
    assert parsed == []
    if not terminal:
        assert ":notes — Open Notes & Tasks" not in output


def test_action_time_shortcut_loss_does_not_invoke(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from paper_data_suite import teacher_home

    parsed: list[str] = []
    observations = iter((
        _shortcut_observation(_never, parsed),
        NotesMenuObservation(None, "Capability changed."),
        NotesMenuObservation(None, "Capability changed."),
    ))
    monkeypatch.setattr(
        teacher_home, "observe_notes_menu", lambda **kwargs: next(observations),
    )
    code, output = _drive_shortcuts(":notes\nq\n")
    assert code == 0
    assert parsed == []
    assert "Notes shortcut unavailable. Capability changed." in output


def _drive_dashboard_notes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, choices: str, *,
    exit_kind: Exit = Exit.BACK, durability: Durability = Durability.NO_CHANGE,
    change_context: bool = False, terminal: bool = True,
    unavailable: bool = False, parser_refuses: bool = False,
) -> tuple[int, str, list[str], list[str], list[str]]:
    """Exercise actual Home -> dashboard -> existing _NotesAccess boundary."""
    from dataclasses import replace
    from datetime import datetime, timezone

    from paper_data_suite import module_attention_teacher_workflow as workflow
    from paper_data_suite import teacher_home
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

    context = workflow.AttentionContext(
        tmp_path.resolve(), "2026-2027", ("fictional_class",),
    )
    current = [context]
    evaluations: list[str] = []
    visits: list[str] = []
    parsed: list[str] = []

    def evaluate(
        root: Path, year: str, class_id: str, owners: tuple[str, ...],
    ) -> workflow.AttentionRun:
        evaluations.append(class_id)
        rows = tuple(
            AttentionModuleRow(
                component.component_id, component.display_name,
                "evaluated_items" if component.component_id == "portia"
                else "not_evaluated", "declared_unvalidated", "valid",
                items=tuple(
                    AttentionItem("portia", 1, code, class_id, None, None)
                    for code in (
                        "portia_follow_up_due", "portia_follow_up_overdue",
                        "portia_review_incomplete", "portia_recovery_required",
                        "portia_support_process_dependency_attention",
                        "portia_support_process_review_overdue",
                    )
                ) if component.component_id == "portia" else (),
            )
            for component in APPROVED_COMPONENTS if component.launchable
        )
        observation = build_dashboard_observation(
            scope=DashboardScope(root, year, class_id, owners),
            projection=AttentionProjection(rows, "partial", 1, 0, class_id),
            owner_states=(("portia", "evaluated"),),
            observed_at=datetime(2026, 12, 13, tzinfo=timezone.utc),
        )
        return workflow.AttentionRun("selected_evaluated", dashboard=observation)

    def invoke(request: Request, **kwargs: object) -> Result:
        visits.append(request.return_token)
        if change_context:
            current[0] = replace(context, year="2027-2028")
        return Result(request.return_token, exit_kind, durability)

    def observe(**kwargs: object) -> NotesMenuObservation:
        if unavailable:
            return NotesMenuObservation(None, "Synthetic Notes unavailable.")
        if parser_refuses:
            def refuse(value: str, **kwargs: object) -> None:
                parsed.append(value)
                return None

            return NotesMenuObservation(
                NotesMenuInterface(
                    _interface_context(), invoke,
                    SimpleNamespace(
                        PromptKind=Prompt, SharedTeacherCommand=Command,
                        parse_shared_teacher_command=refuse,
                    ),
                ), "",
            )
        return _shortcut_observation(invoke, parsed)

    original = workflow.run_manual_attention

    def dashboard(**kwargs: object) -> bool:
        return original(  # type: ignore[arg-type]
            **kwargs, read_context=lambda: current[0], evaluate=evaluate,
        )

    monkeypatch.setattr(workflow, "run_manual_attention", dashboard)
    monkeypatch.setattr(teacher_home, "observe_notes_menu", observe)
    code, output = _drive_shortcuts(choices, terminal=terminal)
    return code, output, evaluations, visits, parsed


@pytest.mark.parametrize("entry", ["t", "  :NoTeS  "])
def test_dashboard_notes_preserve_filtered_second_page_and_counts(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, entry: str,
) -> None:
    code, text, evaluations, visits, parsed = _drive_dashboard_notes(
        monkeypatch, tmp_path,
        "10\n1\n6\ne\nf\n1\nn\n1\nn\n" + entry + "\nb\n\nq\n",
        durability=Durability.COMMITTED,
    )
    assert code == 0
    assert evaluations == ["fictional_class"]
    assert len(visits) == 1
    assert parsed == ([entry + "\n"] if entry != "t" else [])
    views = [
        view.split("Selection: ", 1)[0]
        for view in text.split("Attention Needed — fictional_class | 2026-2027")[1:]
    ]
    assert sum("Page 2 of 2" in view for view in views) == 2
    assert text.count("Application: Portia") == 3
    assert text.count("Overdue Support Process reviews (1 reported)") == 2
    assert "Durability: committed" in text
    assert "Results may be out of date." not in text
    assert ":notes. Notes & Tasks" in text
    assert visits[0] not in text


@pytest.mark.parametrize("exit_kind", [Exit.MAIN_MENU, Exit.QUIT])
def test_dashboard_notes_honor_core_destination(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, exit_kind: Exit,
) -> None:
    _, text, evaluations, visits, _ = _drive_dashboard_notes(
        monkeypatch, tmp_path, "10\n1\n6\ne\nt\nq\n", exit_kind=exit_kind,
    )
    assert evaluations == ["fictional_class"]
    assert len(visits) == 1
    assert text.count("Attention Needed — fictional_class | 2026-2027") == 1
    assert text.count("Paper Data Suite\nTeacher Home\n") == (
        2 if exit_kind is Exit.MAIN_MENU else 1
    )


def test_dashboard_notes_changed_year_discards_observation(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    _, text, evaluations, visits, _ = _drive_dashboard_notes(
        monkeypatch, tmp_path, "10\n1\n6\ne\nt\nq\n", change_context=True,
    )
    assert evaluations == ["fictional_class"]
    assert len(visits) == 1
    assert "Classroom context changed. Prior observation discarded." in text
    assert text.count("Attention Needed — fictional_class | 2026-2027") == 1


@pytest.mark.parametrize("choices", [
    "10\n1\n6\n:notes\nq\n",
    "10\n1\n6\ne\nr\n:notes\n\nq\n",
    "10\n1\n6\ne\n1\n:notes\nb\n\nq\n",
    "10\n1\n6\ne\nf\n:notes\n\nq\n",
])
def test_dashboard_nonadmitted_prompts_never_parse_notes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, choices: str,
) -> None:
    _, _, _, visits, parsed = _drive_dashboard_notes(
        monkeypatch, tmp_path, choices,
    )
    assert visits == parsed == []


@pytest.mark.parametrize("entry", ["t", ":notes"])
def test_dashboard_redirected_input_does_not_open_notes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, entry: str,
) -> None:
    _, text, _, visits, parsed = _drive_dashboard_notes(
        monkeypatch, tmp_path, "10\n1\n6\ne\n" + entry + "\n\nq\n",
        terminal=False,
    )
    assert visits == parsed == []
    assert ":notes. Notes & Tasks" not in text


@pytest.mark.parametrize("entry", ["t", ":notes"])
def test_dashboard_unavailable_notes_preserves_observation(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, entry: str,
) -> None:
    _, text, evaluations, visits, parsed = _drive_dashboard_notes(
        monkeypatch, tmp_path, "10\n1\n6\ne\n" + entry + "\n\nq\n",
        unavailable=True,
    )
    assert evaluations == ["fictional_class"]
    assert visits == parsed == []
    assert "unavailable" in text
    assert text.count("Attention Needed — fictional_class | 2026-2027") == 2


def test_dashboard_core_parser_refusal_never_visits(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    _, text, evaluations, visits, parsed = _drive_dashboard_notes(
        monkeypatch, tmp_path, "10\n1\n6\ne\n:notes\n\nq\n",
        parser_refuses=True,
    )
    assert evaluations == ["fictional_class"]
    assert visits == []
    assert parsed == [":notes\n"]
    assert "Core command recognition failed" in text
