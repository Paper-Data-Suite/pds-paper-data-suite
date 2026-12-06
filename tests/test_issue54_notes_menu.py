"""Suite #54: nonmutating local Notes admission boundary."""

from __future__ import annotations

from enum import Enum
from types import SimpleNamespace
from typing import cast

import pytest

from paper_data_suite.evergreen_local_compatibility import LocalCompatibilityReport
from paper_data_suite.teacher_experience_contracts import (
    CoreTeacherContractError,
    CoreTeacherContractObservation,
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
