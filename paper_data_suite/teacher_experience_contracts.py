"""Read-only observation of installed Core teacher-interface capabilities.

The original primitive observer remains backwards compatible. Classroom
and Notes menu admission are separately assessed through the same v1 contract
and local compatibility boundary.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from importlib import import_module
from types import ModuleType

from paper_data_suite.evergreen_local_compatibility import (
    LocalCompatibilityReport,
    inspect_local_compatibility,
)

_CONTRACT_MODULE = "pds_core.teacher_experience"
_HEADER_TOKEN = "terminal.header.v1"
_COMMAND_TOKEN = "terminal.notes_command.v1"
_MAX_CAPABILITIES = 64


class CoreTeacherContractError(RuntimeError):
    """Installed Core claims an unusable or inconsistent teacher interface."""


@dataclass(frozen=True, slots=True)
class CoreTeacherContractObservation:
    """Implemented primitive availability, not menu or release qualification."""

    contract_present: bool
    advertised_capabilities: frozenset[str]
    header_available: bool
    notes_recognizer_available: bool


def _required_module(
    name: str, importer: Callable[[str], ModuleType]
) -> ModuleType:
    try:
        return importer(name)
    except (ImportError, AttributeError, TypeError, ValueError) as error:
        # A claimed symbol is broken, not an optional missing feature.
        raise CoreTeacherContractError(
            f"Installed Core teacher interface is incompatible: {name}."
        ) from error


def observe_core_teacher_contract(
    *, importer: Callable[[str], ModuleType] = import_module
) -> CoreTeacherContractObservation:
    """Inspect the two implemented v1 primitives without invoking menus.

    Absence of the teacher_experience module itself means pre-contract Core.
    A nested missing import or a broken claimed API fails explicitly. Do not
    call this to establish wheel authenticity, Notes access or teacher identity.
    """
    try:
        contract = importer(_CONTRACT_MODULE)
    except ModuleNotFoundError as error:
        if error.name == _CONTRACT_MODULE:
            return CoreTeacherContractObservation(
                contract_present=False,
                advertised_capabilities=frozenset(),
                header_available=False,
                notes_recognizer_available=False,
            )
        raise CoreTeacherContractError(
            "Installed Core teacher interface has a missing dependency."
        ) from error
    except (ImportError, AttributeError, TypeError, ValueError) as error:
        raise CoreTeacherContractError(
            "Installed Core teacher interface could not be imported."
        ) from error

    if getattr(contract, "TEACHER_EXPERIENCE_CONTRACT_VERSION", None) != "1":
        raise CoreTeacherContractError(
            "Installed Core teacher interface has unsupported contract version."
        )
    declaration = getattr(contract, "get_teacher_experience_capabilities", None)
    if not callable(declaration):
        raise CoreTeacherContractError(
            "Installed Core teacher interface lacks capability declaration."
        )
    try:
        advertised = declaration()
    except Exception as error:
        raise CoreTeacherContractError(
            "Installed Core teacher capability inquiry failed."
        ) from error
    if (
        type(advertised) is not frozenset
        or len(advertised) > _MAX_CAPABILITIES
        or any(type(item) is not str or not item for item in advertised)
    ):
        raise CoreTeacherContractError(
            "Installed Core teacher capability declaration is malformed."
        )

    if _HEADER_TOKEN in advertised:
        ui = _required_module("pds_core.teacher_ui", importer)
        if not (
            isinstance(getattr(ui, "TeacherScreenHeader", None), type)
            and callable(getattr(ui, "render_teacher_header", None))
            and callable(getattr(ui, "print_teacher_header", None))
        ):
            raise CoreTeacherContractError(
                "Installed Core advertises a broken teacher-header API."
            )
    if _COMMAND_TOKEN in advertised:
        commands = _required_module("pds_core.teacher_commands", importer)
        if not (
            isinstance(getattr(commands, "PromptKind", None), type)
            and isinstance(getattr(commands, "SharedTeacherCommand", None), type)
            and callable(getattr(commands, "parse_shared_teacher_command", None))
        ):
            raise CoreTeacherContractError(
                "Installed Core advertises a broken shared-command API."
            )
    return CoreTeacherContractObservation(
        contract_present=True,
        advertised_capabilities=advertised,
        header_available=_HEADER_TOKEN in advertised,
        notes_recognizer_available=_COMMAND_TOKEN in advertised,
    )


_CLASSROOM_TOKENS = frozenset({"classroom.menu.v1", "classroom.roster_edits.v1"})


@dataclass(frozen=True, slots=True)
class ClassroomMenuInterface:
    """Validated local public interface, not authorization or wheel provenance."""

    context: object
    invoke: Callable[..., object]


@dataclass(frozen=True, slots=True)
class ClassroomMenuObservation:
    interface: ClassroomMenuInterface | None
    reason: str

    @property
    def available(self) -> bool:
        return self.interface is not None


def observe_classroom_menu(
    *,
    probe: Callable[[], CoreTeacherContractObservation] = observe_core_teacher_contract,
    importer: Callable[[str], object] = import_module,
    inspect_compatibility: Callable[[], LocalCompatibilityReport] = (
        inspect_local_compatibility
    ),
) -> ClassroomMenuObservation:
    """Check public interface shape without opening Core records or menus."""
    try:
        try:
            observed = probe()
        except CoreTeacherContractError:
            return ClassroomMenuObservation(
                None, "Core teacher contract is incompatible or malformed."
            )
        if not observed.contract_present:
            return ClassroomMenuObservation(None, "Core teacher contract unavailable.")
        if not _CLASSROOM_TOKENS.issubset(observed.advertised_capabilities):
            return ClassroomMenuObservation(
                None, "Installed Core lacks the required classroom capabilities."
            )
        core = inspect_compatibility().for_component("core")
        if core is None or not core.locally_compatible:
            return ClassroomMenuObservation(
                None, "Core is not locally compatible in this environment."
            )
        context = importer("pds_core.teacher_context")
        menus = importer("pds_core.teacher_menus")
        required_types = (
            "SharedTeacherMenuRequest", "SharedTeacherMenuResult",
            "TeacherMenuExit", "TeacherDurability", "TeacherChangeScope",
        )
        invoke = getattr(menus, "run_workspace_classroom_menu", None)
        if not all(
            isinstance(getattr(context, name, None), type)
            for name in required_types
        ) or not callable(invoke):
            return ClassroomMenuObservation(
                None, "Installed Core exposes a broken classroom menu interface."
            )
        return ClassroomMenuObservation(ClassroomMenuInterface(context, invoke), "")
    except Exception:
        # Broken local metadata/contract must not disable unrelated Home options.
        return ClassroomMenuObservation(
            None, "Core classroom compatibility or interface inspection failed."
        )


_NOTES_TOKENS = frozenset({"notes.records.v1", "notes.menu.v1"})


@dataclass(frozen=True, slots=True)
class NotesMenuInterface:
    """Public Notes handoff and optional, independently observed recognizer."""

    context: object
    invoke: Callable[..., object]
    commands: object | None = None


@dataclass(frozen=True, slots=True)
class NotesMenuObservation:
    interface: NotesMenuInterface | None
    reason: str

    @property
    def available(self) -> bool:
        return self.interface is not None

    @property
    def shortcut_available(self) -> bool:
        return self.interface is not None and self.interface.commands is not None


def _enum_has_values(module: object, name: str, values: set[str]) -> bool:
    enum_type = getattr(module, name, None)
    return (
        isinstance(enum_type, type)
        and issubclass(enum_type, Enum)
        and values.issubset({member.value for member in enum_type})
    )


def observe_notes_menu(
    *,
    probe: Callable[[], CoreTeacherContractObservation] = observe_core_teacher_contract,
    importer: Callable[[str], object] = import_module,
    inspect_compatibility: Callable[[], LocalCompatibilityReport] = (
        inspect_local_compatibility
    ),
) -> NotesMenuObservation:
    """Observe admission without resolving a workspace or opening Notes."""
    try:
        try:
            observed = probe()
        except CoreTeacherContractError:
            return NotesMenuObservation(
                None, "Core teacher contract is incompatible or malformed."
            )
        if not observed.contract_present:
            return NotesMenuObservation(None, "Core teacher contract unavailable.")
        if not _NOTES_TOKENS.issubset(observed.advertised_capabilities):
            return NotesMenuObservation(
                None, "Installed Core lacks the required Notes capabilities."
            )
        core = inspect_compatibility().for_component("core")
        if core is None or not core.locally_compatible:
            return NotesMenuObservation(
                None, "Core is not locally compatible in this environment."
            )
        context = importer("pds_core.teacher_context")
        menus = importer("pds_core.teacher_menus")
        invoke = getattr(menus, "run_notes_tasks_menu", None)
        required_types = (
            "SharedTeacherMenuRequest", "SharedTeacherMenuResult",
            "TeacherContextHint",
        )
        if (
            not all(isinstance(getattr(context, name, None), type)
                    for name in required_types)
            or not callable(invoke)
            or not _enum_has_values(context, "TeacherMenuExit", {
                "back", "main_menu", "quit", "cancelled", "unavailable", "failed",
            })
            or not _enum_has_values(context, "TeacherDurability", {
                "no_change", "committed", "partial", "indeterminate",
            })
            or not _enum_has_values(context, "TeacherChangeScope", {"notes"})
        ):
            return NotesMenuObservation(
                None, "Installed Core exposes a broken Notes menu interface."
            )
        commands = None
        if (
            observed.notes_recognizer_available
            and _COMMAND_TOKEN in observed.advertised_capabilities
        ):
            try:
                candidate = importer("pds_core.teacher_commands")
                if (
                    _enum_has_values(candidate, "PromptKind", {"menu_choice"})
                    and _enum_has_values(candidate, "SharedTeacherCommand", {"notes"})
                    and getattr(
                        getattr(candidate, "PromptKind"), "MENU_CHOICE", None
                    ) is not None
                    and getattr(
                        getattr(candidate, "SharedTeacherCommand"), "NOTES", None
                    ) is not None
                    and callable(
                        getattr(candidate, "parse_shared_teacher_command", None)
                    )
                ):
                    commands = candidate
            except Exception:
                # A shortcut is optional; numbered entry has its own admission.
                pass
        return NotesMenuObservation(NotesMenuInterface(context, invoke, commands), "")
    except Exception:
        return NotesMenuObservation(
            None, "Core Notes compatibility or interface inspection failed."
        )
