"""Interactive, read-only-first teacher home for the Suite terminal shell.

The home displays approved local launch eligibility without loading producer
providers, workspaces, Notes or student records. Foreground launches delegate to
Suite's existing ``pds launch`` policy function, supplied by the CLI.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from importlib import import_module
from typing import TextIO

from paper_data_suite.application_launching import (
    ApplicationLaunchExecutionError,
    ApplicationLaunchRefusedError,
)
from paper_data_suite.applications import (
    ApplicationInventory,
    ApplicationInventoryError,
    ApplicationLaunchStatus,
    ApplicationObservation,
)
from paper_data_suite.evergreen_local_application_inventory import (
    collect_local_launch_inventory,
)
from paper_data_suite.evergreen_local_compatibility import LocalInspectionError
from paper_data_suite.evergreen_local_registry import APPROVED_COMPONENTS
from paper_data_suite.notes_tasks_menu import (
    inspect_notes_return_context,
    invoke_notes_menu,
)
from paper_data_suite.settings import SuiteSettingsError, load_suite_settings
from paper_data_suite.shared_teacher_menu import SharedMenuReturn
from paper_data_suite.teacher_experience_contracts import (
    CoreTeacherContractError,
    CoreTeacherContractObservation,
    NotesMenuObservation,
    observe_classroom_menu,
    observe_core_teacher_contract,
    observe_notes_menu,
)
from paper_data_suite.teacher_screen_display import clear_teacher_screen
from paper_data_suite.workspace_classroom_menu import (
    ClassroomReturn,
    inspect_classroom_return_context,
    invoke_classroom_menu,
)


@dataclass(frozen=True, slots=True)
class HomeApplication:
    """One ordered, approved application; never an alternate launch authority."""

    component_id: str
    display_name: str
    purpose: str
    status: str
    selectable: bool
    unavailable_reason: str
    remediation: str


_WORKFLOWS: tuple[tuple[str, str, str], ...] = (
    (
        "Workspace & Classroom Management",
        "Open the Core-owned administration menu when locally compatible.",
        "Existing standalone commands: pds workspace and pds setup.",
    ),
    (
        "Notes & Tasks",
        "Open Core workspace-native Ideas, Tasks and Reflections.",
        "Run pds doctor to inspect the installed environment.",
    ),
    (
        "Process Returned Papers",
        "Explicit local-file preview or Core inbox page selection; "
        "retention and eligible dispatch require two separate teacher consents.",
        "Choose 9 to review papers. No writes occur on entry or preview.",
    ),
    (
        "Attention Needed",
        "Manual class-scoped review of selected module attention. "
        "Nothing is evaluated before you explicitly confirm.",
        "An available application or valid provider is not evidence of zero attention.",
    ),
)


class _Header:
    """Per-session Core v1 header adapter with honest pre-contract fallback."""

    def __init__(
        self,
        *,
        probe: Callable[[], CoreTeacherContractObservation],
        importer: Callable[[str], object],
    ) -> None:
        self._ui: object | None = None
        self.notice: str | None = None
        try:
            observation = probe()
            if observation.header_available:
                self._ui = importer("pds_core.teacher_ui")
        except (CoreTeacherContractError, ImportError, AttributeError, TypeError):
            self.notice = (
                "Core teacher-header interface is incompatible; using plain text. "
                "Run pds doctor for diagnostics."
            )

    def print(self, title: str, *, output: TextIO) -> None:
        # Screen lifecycle belongs to Suite, not Core's pure header renderer.
        clear_teacher_screen(output)
        if self._ui is not None:
            try:
                header_type = getattr(self._ui, "TeacherScreenHeader")
                printer = getattr(self._ui, "print_teacher_header")
                header = header_type(
                    application_name="Paper Data Suite", screen_title=title
                )
                printer(header, output=output, color="auto")
                return
            except (
                AttributeError,
                ImportError,
                OSError,
                RuntimeError,
                TypeError,
                ValueError,
            ):
                self._ui = None
                self.notice = (
                    "Core teacher-header rendering failed; using plain text. "
                    "Run pds doctor for diagnostics."
                )
        output.write(f"Paper Data Suite\n{title}\n")


def is_interactive_terminal(*, input_stream: TextIO, output: TextIO) -> bool:
    """Require both actual terminal input and terminal output before prompting."""
    try:
        return bool(input_stream.isatty()) and bool(output.isatty())
    except (AttributeError, OSError, ValueError):
        return False


def _status_label(status: ApplicationLaunchStatus) -> str:
    return {
        ApplicationLaunchStatus.AVAILABLE: "available",
        ApplicationLaunchStatus.NOT_INSTALLED: "not installed",
        ApplicationLaunchStatus.INCOMPATIBLE: "incompatible",
        ApplicationLaunchStatus.UNAVAILABLE: "launcher unavailable",
    }[status]


def _safe_unavailable_details(
    observed: ApplicationObservation | None,
) -> tuple[str, str]:
    """Give actionable categories without echoing unchecked metadata or paths.

    The authoritative detail remains ``pds modules``. Producer/package error
    strings can contain private installation paths or active terminal controls,
    so they must never be interpolated into Suite's interactive home.
    """
    if observed is None:
        return (
            "Current-environment inventory could not establish launch eligibility.",
            "Run pds modules to inspect and repair the local installation.",
        )
    if observed.status is ApplicationLaunchStatus.NOT_INSTALLED:
        return (
            "The approved application is not installed in this Python environment.",
            "Install its official module wheel into this environment, then rerun "
            "pds modules.",
        )
    if observed.status is ApplicationLaunchStatus.INCOMPATIBLE:
        return (
            "Installed dependency or entry-point metadata did not qualify.",
            "Run pds modules to identify the incompatible component and repair it "
            "before launching.",
        )
    if observed.status is ApplicationLaunchStatus.UNAVAILABLE:
        return (
            "The approved current-environment application launcher is unavailable.",
            "Run pds modules to inspect launcher resolution and remediation.",
        )
    if observed.launcher_path is None:
        return (
            "Local metadata qualified but no approved launcher was resolved.",
            "Run pds modules and repair the current-environment launcher.",
        )
    return ("", "")


def build_home_applications(
    inventory: ApplicationInventory | None,
) -> tuple[HomeApplication, ...]:
    """Render only the six approved app IDs, never arbitrary installed packages."""
    rows: list[HomeApplication] = []
    for approved in APPROVED_COMPONENTS:
        if not approved.launchable:
            continue
        found = inventory.for_component(approved.component_id) if inventory else None
        usable = (
            found is not None
            and found.status is ApplicationLaunchStatus.AVAILABLE
            and found.launcher_path is not None
        )
        explanation, remediation = _safe_unavailable_details(found)
        rows.append(
            HomeApplication(
                component_id=approved.component_id,
                display_name=approved.display_name,
                purpose=found.purpose if found else "Inspect with pds modules",
                status=(
                    "launcher unavailable"
                    if found is not None
                    and found.status is ApplicationLaunchStatus.AVAILABLE
                    and found.launcher_path is None
                    else _status_label(found.status)
                    if found is not None
                    else "unavailable"
                ),
                selectable=usable,
                unavailable_reason=explanation,
                remediation=remediation,
            )
        )
    return tuple(rows)


def _load_recent_component_ids() -> tuple[str, ...]:
    return load_suite_settings().recent_components


def _choice(
    input_stream: TextIO, output: TextIO, *, raw: bool = False,
) -> str | None:
    output.write("Selection: ")
    output.flush()
    try:
        entered = input_stream.readline()
    except (EOFError, KeyboardInterrupt, OSError, UnicodeError):
        return None
    if not entered:
        return None
    # Do not echo or log untrusted input; do not treat multiline text as commands.
    if len(entered) > 64:
        return ""
    return entered if raw else entered.strip().casefold()


def _navigation(value: str, *, at_home: bool) -> str | None:
    if value == "q":
        return "quit"
    if value == "m" or (value == "b" and not at_home):
        return "home"
    if value == "b" and at_home:
        return "already-home"
    return None


class _NotesAccess:
    """Explicit safe-menu dispatch; no global prompt interception."""

    def __init__(
        self,
        *,
        input_stream: TextIO,
        output: TextIO,
        observe: Callable[[], NotesMenuObservation],
        refresh: Callable[[SharedMenuReturn], tuple[str, ...]],
    ) -> None:
        self.input_stream = input_stream
        self.output = output
        self.observe = observe
        self.refresh = refresh
        self.notice = ""
        self.terminal_failed = False

    def interactive(self) -> bool:
        return is_interactive_terminal(
            input_stream=self.input_stream, output=self.output,
        )

    def show_prompt_hint(self, observed: NotesMenuObservation) -> None:
        if self.interactive() and observed.shortcut_available:
            self.output.write(":notes — Open Notes & Tasks\n")
        if self.notice:
            self.output.write(self.notice + "\n")
            self.notice = ""

    def shortcut(self, raw: str) -> str | None:
        """Only called at explicitly audited Suite-owned choice prompts."""
        if not self.interactive() or raw.strip().casefold() != ":notes":
            return None
        # Exact unavailable requests receive an explanation, not a menu call.
        # Recognition is delegated to the current, admitted Core parser.
        current = self.observe()
        if not current.shortcut_available or current.interface is None:
            self.notice = (
                "Notes shortcut unavailable. "
                + (current.reason or "Installed Core lacks a usable command parser.")
                + " Run pds doctor to inspect the installed environment."
            )
            return "back"
        commands = current.interface.commands
        try:
            kind = getattr(getattr(commands, "PromptKind"), "MENU_CHOICE")
            expected = getattr(getattr(commands, "SharedTeacherCommand"), "NOTES")
            recognized = getattr(commands, "parse_shared_teacher_command")(
                raw, prompt_kind=kind, interactive=self.interactive(), allow_notes=True,
            )
            if recognized is not expected:
                raise ValueError("Core did not recognize the exact command")
        except Exception:
            self.notice = (
                "Notes shortcut unavailable. Core command recognition failed. "
                "Run pds doctor to inspect the installed environment."
            )
            return "back"
        return self.visit(current)

    def visit(self, observed: NotesMenuObservation) -> str:
        """Honor independent receipt navigation and durability."""
        if observed.interface is None:
            self.notice = observed.reason
            return "back"
        outcome = invoke_notes_menu(
            observed.interface, input_stream=self.input_stream, output=self.output,
            interactive=self.interactive(),
        )
        destination = (
            "quit" if outcome.quit_suite
            else "home" if outcome.exit_kind == "main_menu"
            else "back"
        )
        try:
            lines = outcome.lines
            if outcome.invoked:
                lines += self.refresh(outcome)
            if lines:
                # Core's last screen remains visible until acknowledged.
                self.output.write(
                    "\nNotes & Tasks Result\n" + "\n".join(lines) + "\n"
                )
                self.output.flush()
                if destination != "quit":
                    while True:
                        self.output.write(
                            "\nEnter / B: Continue   M: Teacher Home   Q: Quit Suite\n"
                        )
                        choice = _choice(self.input_stream, self.output)
                        if choice is None or choice == "q":
                            destination = "quit"
                            break
                        if choice == "m":
                            destination = "home"
                            break
                        if choice in {"", "b"}:
                            break
                        self.output.write("Choose Enter, B, M, or Q.\n")
            if destination == "quit":
                self.output.write("Leaving Paper Data Suite.\n")
                self.output.flush()
            return destination
        except (OSError, UnicodeError, ValueError, KeyboardInterrupt):
            self.terminal_failed = True
            return "quit"


def _home_screen(
    *,
    output: TextIO,
    header: _Header,
    applications: tuple[HomeApplication, ...],
    inventory_failed: bool,
    classroom_available: bool = False,
    notes_available: bool = False,
) -> None:
    header.print("Teacher Home", output=output)
    if header.notice:
        output.write(f"{header.notice}\n")
    if inventory_failed:
        output.write(
            "Application inventory unavailable; inspect with pds modules.\n"
        )
    output.write("\nApplications (current environment; provenance not verified)\n")
    for number, app in enumerate(applications, start=1):
        output.write(f" {number}. {app.display_name} — {app.status}\n")
        output.write(f"    {app.purpose}\n")
    output.write("\nTeacher workflows\n")
    for number, (name, _, _) in enumerate(_WORKFLOWS, start=7):
        status = (
            "preview + consent-gated processing" if number == 9
            else "manual, opt-in" if number == 10
            else "available" if (number == 7 and classroom_available)
            or (number == 8 and notes_available)
            else "not yet available"
        )
        output.write(f" {number}. {name} — {status}\n")
    output.write(" 11. Recent Applications — previously opened applications only\n")
    output.write(" 12. Help & Diagnostics\n")
    output.write("\nH. Help   B. Back   M. Main Menu   Q. Quit\n")


def _view(
    *,
    output: TextIO,
    input_stream: TextIO,
    header: _Header,
    title: str,
    lines: tuple[str, ...],
    notes_access: _NotesAccess | None = None,
) -> bool:
    """Show a Suite-owned informational screen. True means quit entire shell."""
    while True:
        header.print(title, output=output)
        output.write("\n" + "\n".join(lines) + "\n")
        output.write("\nB. Back   M. Main Menu   Q. Quit\n")
        if notes_access is not None:
            notes_access.show_prompt_hint(notes_access.observe())
        raw = _choice(input_stream, output, raw=notes_access is not None)
        if raw is None:
            return True
        if notes_access is not None:
            destination = notes_access.shortcut(raw)
            if destination is not None:
                if destination == "back":
                    continue
                return destination == "quit"
        entered = raw.strip().casefold()
        if _navigation(entered, at_home=False) == "quit":
            return True
        if _navigation(entered, at_home=False) == "home":
            return False
        output.write("Choose B, M, or Q.\n")


def _launch(
    *,
    app: HomeApplication,
    output: TextIO,
    header: _Header,
    launch: Callable[[str], int],
) -> bool:
    """Return whether the foreground launch completed successfully."""
    if not app.selectable:
        header.print("Application Unavailable", output=output)
        output.write(
            f"{app.display_name} cannot be launched ({app.status}).\n"
            f"Reason: {app.unavailable_reason}\n"
            f"Next step: {app.remediation}\n"
        )
        return False
    # CLI's existing _run_launch() is the authorization, action-time inventory
    # recheck, foreground subprocess and recent-component recording authority.
    output.write(f"Opening {app.display_name} through pds launch...\n")
    output.flush()
    try:
        result = launch(app.component_id)
    except KeyboardInterrupt:
        header.print("Application Result", output=output)
        output.write("Application launch interrupted; returning to Teacher Home.\n")
        return False
    except (ApplicationLaunchExecutionError, ApplicationLaunchRefusedError, OSError):
        # Bounded launcher failures should not end the interactive Suite shell.
        # Do not print raw exception text: it may contain private local paths.
        header.print("Application Result", output=output)
        output.write(
            "Application launch was refused or could not start. "
            "Run pds modules for current-environment diagnostics. "
            "Returning to Teacher Home.\n"
        )
        return False
    header.print("Application Result", output=output)
    if result == 0:
        output.write(f"Returned from {app.display_name}.\n")
        return True
    else:
        output.write(
            f"{app.display_name} did not complete successfully "
            f"(Suite launch status {result}). Returning to Teacher Home.\n"
        )
    return False


def _recent_screen(
    *,
    input_stream: TextIO,
    output: TextIO,
    header: _Header,
    recent: Callable[[], tuple[str, ...]],
    launch: Callable[[str], int],
    notes_access: _NotesAccess,
    refresh_applications: Callable[[], tuple[HomeApplication, ...]],
) -> bool:
    def read_recent() -> tuple[
        dict[str, HomeApplication], tuple[str, ...], str | None
    ]:
        by_id = {app.component_id: app for app in refresh_applications()}
        try:
            return by_id, tuple(value for value in recent() if value in by_id)[:5], None
        except (SuiteSettingsError, OSError):
            return by_id, (), (
                "Recent application settings could not be read; "
                "no settings were changed."
            )

    by_id, ids, read_error = read_recent()
    notice: str | None = None
    while True:
        header.print("Recent Applications", output=output)
        output.write(
            "\nThis is application history, not a list of recent work items.\n"
            "Select a number to open the application normally.\n"
        )
        if notice:
            output.write(notice + "\n")
            notice = None
        if read_error:
            output.write(read_error + "\n")
            output.write("Run pds settings show for details, or refresh.\n")
        elif not ids:
            output.write("No recent applications.\n")
        for number, component_id in enumerate(ids, start=1):
            app = by_id[component_id]
            output.write(f" {number}. {app.display_name} — {app.status}\n")
        output.write("\nR. Refresh   B. Back   M. Main Menu   Q. Quit\n")
        notes_access.show_prompt_hint(notes_access.observe())
        raw = _choice(input_stream, output, raw=True)
        if raw is None:
            return True
        destination = notes_access.shortcut(raw)
        if destination is not None:
            if destination == "back":
                by_id, ids, read_error = read_recent()
                continue
            return destination == "quit"
        choice = raw.strip().casefold()
        if _navigation(choice, at_home=False) == "quit":
            return True
        if _navigation(choice, at_home=False) == "home":
            return False
        if choice == "r":
            by_id, ids, read_error = read_recent()
            continue
        if choice.isascii() and choice.isdecimal() and 1 <= int(choice) <= len(ids):
            selected = ids[int(choice) - 1]
            previous_ids = ids
            by_id, ids, read_error = read_recent()
            if read_error:
                continue
            if ids != previous_ids:
                notice = "Recent history changed. Choose again from the refreshed list."
                continue
            app = by_id[selected]
            if not app.selectable:
                notice = (
                    f"{app.display_name} cannot be launched ({app.status}).\n"
                    f"Reason: {app.unavailable_reason}\n"
                    f"Next step: {app.remediation}"
                )
                continue
            # The existing CLI launcher still revalidates the selected ID.
            if _launch(app=app, output=output, header=header, launch=launch):
                return False
            # Failed launch feedback must survive the next screen clear.
            return _wait_on_diagnostic_result(input_stream, output)
        output.write("Choose a listed application, R, B, M, or Q.\n")


def _wait_on_diagnostic_result(input_stream: TextIO, output: TextIO) -> bool:
    """Keep the result visible until the teacher explicitly leaves it."""
    while True:
        output.write("\nEnter / B / M: Teacher Home   Q: Quit Suite\n")
        entered = _choice(input_stream, output)
        if entered is None or _navigation(entered, at_home=False) == "quit":
            return True
        if entered == "" or _navigation(entered, at_home=False) == "home":
            return False
        output.write("Choose Enter, B, M, or Q.\n")


def _diagnostic_screen(
    *,
    input_stream: TextIO,
    output: TextIO,
    header: _Header,
    doctor: Callable[[], int],
    show_help: Callable[[], None],
    notes_access: _NotesAccess,
) -> bool:
    while True:
        header.print("Help & Diagnostics", output=output)
        output.write(
            "\n1. Run pds doctor (explicit read-only diagnosis)\n"
            "2. Show pds --help\n\nB. Back   M. Main Menu   Q. Quit\n"
        )
        notes_access.show_prompt_hint(notes_access.observe())
        raw = _choice(input_stream, output, raw=True)
        if raw is None:
            return True
        destination = notes_access.shortcut(raw)
        if destination is not None:
            if destination == "back":
                continue
            return destination == "quit"
        choice = raw.strip().casefold()
        if _navigation(choice, at_home=False) == "quit":
            return True
        if _navigation(choice, at_home=False) == "home":
            return False
        if choice == "1":
            header.print("Diagnostics Result", output=output)
            try:
                code = doctor()
            except KeyboardInterrupt:
                output.write("Doctor interrupted; returning to Teacher Home.\n")
                return False
            output.write(f"Doctor completed (status {code}).\n")
            return _wait_on_diagnostic_result(input_stream, output)
        if choice == "2":
            header.print("Command-Line Help", output=output)
            show_help()
            return _wait_on_diagnostic_result(input_stream, output)
        output.write("Choose 1, 2, B, M, or Q.\n")


def run_teacher_home(
    *,
    input_stream: TextIO,
    output: TextIO,
    collect_inventory: Callable[[], ApplicationInventory] = (
        collect_local_launch_inventory
    ),
    launch: Callable[[str], int],
    doctor: Callable[[], int],
    attention_launch: Callable[[str, Callable[[], bool]], int] | None = None,
    show_help: Callable[[], None],
    recent: Callable[[], tuple[str, ...]] = _load_recent_component_ids,
    observe_contract: Callable[[], CoreTeacherContractObservation] = (
        observe_core_teacher_contract
    ),
    core_importer: Callable[[str], object] = import_module,
    refresh_classroom_context: Callable[[ClassroomReturn], tuple[str, ...]] = (
        inspect_classroom_return_context
    ),
    refresh_notes_context: Callable[[SharedMenuReturn], tuple[str, ...]] = (
        inspect_notes_return_context
    ),
) -> int:
    """Run an injected foreground shell; zero settings/workspace writes on entry."""
    header = _Header(probe=observe_contract, importer=core_importer)

    def observe_inventory() -> ApplicationInventory | None:
        try:
            return collect_inventory()
        except (ApplicationInventoryError, LocalInspectionError, OSError):
            return None

    def open_attention_owner(owner: str, guard: Callable[[], bool]) -> bool:
        # No private diagnostic fields are rendered in this adapter. The
        # production CLI uses its existing launch authority with quiet output
        # and invokes the guard after its final eligibility observation.
        from paper_data_suite.module_attention_owner_policy import (
            CLASS_ATTENTION_OWNERS,
        )

        if (
            attention_launch is None
            or type(owner) is not str
            or owner not in CLASS_ATTENTION_OWNERS
            or not is_interactive_terminal(input_stream=input_stream, output=output)
        ):
            return False
        try:
            current = observe_inventory()
            app = next(
                (row for row in build_home_applications(current)
                 if row.component_id == owner),
                None,
            )
            if app is None or not app.selectable:
                return False
            status = attention_launch(owner, guard)
            return type(status) is int and status == 0
        except (Exception, KeyboardInterrupt):
            return False

    def observe_notes() -> NotesMenuObservation:
        return observe_notes_menu(probe=observe_contract, importer=core_importer)

    notes_access = _NotesAccess(
        input_stream=input_stream, output=output, observe=observe_notes,
        refresh=refresh_notes_context,
    )
    def attention_notes_hint() -> str:
        current = observe_notes()
        # Only one visible destination; T remains an admitted compatibility alias.
        if current.shortcut_available:
            line = ":notes. Notes & Tasks"
        elif current.available:
            line = "T. Notes & Tasks"
        else:
            line = "Notes & Tasks unavailable."
        if notes_access.notice:
            line += "\n" + notes_access.notice
            notes_access.notice = ""
        return line

    def attention_notes_choice(raw: str) -> str | None:
        if not notes_access.interactive():
            return None
        if raw.strip().casefold() == "t":
            current = observe_notes()
            if current.interface is None:
                notes_access.notice = (
                    "My Tasks unavailable. No note was opened or saved. "
                    "Run pds doctor to inspect the installed environment."
                )
                return "back"
            return notes_access.visit(current)
        return notes_access.shortcut(raw)

    while True:
        inventory = observe_inventory()
        applications = build_home_applications(inventory)
        classroom = observe_classroom_menu(
            probe=observe_contract, importer=core_importer,
        )
        notes = observe_notes()
        _home_screen(
            output=output,
            header=header,
            applications=applications,
            inventory_failed=inventory is None,
            classroom_available=classroom.available,
            notes_available=notes.available,
        )
        notes_access.show_prompt_hint(notes)
        raw = _choice(input_stream, output, raw=True)
        if raw is None:
            output.write("Leaving Paper Data Suite.\n")
            return 0
        destination = notes_access.shortcut(raw)
        if destination is not None:
            if destination == "quit":
                return 1 if notes_access.terminal_failed else 0
            continue
        choice = raw.strip().casefold()
        if _navigation(choice, at_home=True) == "quit":
            output.write("Leaving Paper Data Suite.\n")
            return 0
        if _navigation(choice, at_home=True) == "already-home":
            output.write("Already at Teacher Home.\n")
            continue
        if _navigation(choice, at_home=True) == "home":
            continue
        if choice == "h":
            quit_home = _view(
                output=output,
                input_stream=input_stream,
                header=header,
                title="Teacher Home Help",
                notes_access=notes_access,
                lines=(
                    "Choose 1-6 for an eligible installed application.",
                    "The foreground application controls its own menus and commands.",
                    "Choose 7 for the qualified Core classroom administration menu.",
                    "Choose 8 for workspace-native Notes & Tasks when available.",
                    "Personal Tasks are separate from Attention Needed.",
                    "When advertised, :notes opens Notes from this menu, Home, "
                    "Recent Applications, Help & Diagnostics or the attention "
                    "overview.",
                    "Shortcuts do not apply to data entry or result pauses.",
                    "B returns from a Suite view; M redraws home; Q quits Suite.",
                    "Disabled options do not imply empty or evaluated records.",
                    "Use Help & Diagnostics for pds doctor and CLI help.",
                ),
            )
            if quit_home:
                return 1 if notes_access.terminal_failed else 0
            continue
        if (
            choice.isascii()
            and choice.isdecimal()
            and 1 <= int(choice) <= len(applications)
        ):
            _launch(
                app=applications[int(choice) - 1],
                output=output,
                header=header,
                launch=launch,
            )
            continue
        if choice == "9":
            from paper_data_suite.returned_paper_teacher_preview import (
                run_readonly_teacher_papers,
            )

            if run_readonly_teacher_papers(
                input_stream=input_stream,
                output=output,
                show_header=lambda title: header.print(title, output=output),
            ):
                return 0
            continue
        if choice == "10":
            from paper_data_suite.module_attention_teacher_workflow import (
                run_manual_attention,
            )

            if run_manual_attention(
                input_stream=input_stream,
                output=output,
                show_header=lambda title: header.print(title, output=output),
                owner_launch=open_attention_owner if attention_launch else None,
                notes_hint=attention_notes_hint,
                notes_choice=attention_notes_choice,
            ):
                return 1 if notes_access.terminal_failed else 0
            continue
        if choice == "7":
            # Recheck on selection, not merely the earlier Home observation.
            classroom = observe_classroom_menu(
                probe=observe_contract, importer=core_importer,
            )
            if classroom.interface is None:
                if _view(
                    output=output, input_stream=input_stream, header=header,
                    title="Workspace & Classroom Management",
                    lines=(classroom.reason, _WORKFLOWS[0][2],
                           "Run pds doctor to inspect the installed environment."),
                ):
                    return 0
                continue
            outcome = invoke_classroom_menu(
                classroom.interface, input_stream=input_stream, output=output,
                interactive=is_interactive_terminal(
                    input_stream=input_stream, output=output,
                ),
            )
            # No retained class or work selection survives a Home visit. The
            # refresh is read-only even after NO_CHANGE or uncertain outcomes.
            lines = outcome.lines + refresh_classroom_context(outcome)
            try:
                if lines:
                    header.print("Classroom Management Result", output=output)
                    output.write("\n".join(lines) + "\n")
                    if not outcome.quit_suite and _wait_on_diagnostic_result(
                        input_stream, output,
                    ):
                        return 0
                if outcome.quit_suite:
                    output.write("Leaving Paper Data Suite.\n")
                    output.flush()
                    return 0
            except (OSError, UnicodeError, ValueError, KeyboardInterrupt):
                # A lost terminal does not reverse an already committed write.
                # Do not retry the Core call or resume another operation.
                return 1
            continue
        if choice == "8":
            # Recheck on selection. The earlier Home inventory is not authorization.
            notes = observe_notes_menu(probe=observe_contract, importer=core_importer)
            if notes.interface is None:
                if _view(
                    output=output, input_stream=input_stream, header=header,
                    title="Notes & Tasks",
                    lines=(
                        notes.reason, "No note was opened or saved.",
                        _WORKFLOWS[1][2],
                    ),
                ):
                    return 0
                continue
            if notes_access.visit(notes) == "quit":
                return 1 if notes_access.terminal_failed else 0
            continue
        if choice == "11":
            if _recent_screen(
                input_stream=input_stream,
                output=output,
                header=header,
                recent=recent,
                launch=launch,
                notes_access=notes_access,
                refresh_applications=lambda: build_home_applications(
                    observe_inventory()
                ),
            ):
                return 1 if notes_access.terminal_failed else 0
            continue
        if choice == "12":
            if _diagnostic_screen(
                input_stream=input_stream,
                output=output,
                header=header,
                doctor=doctor,
                show_help=show_help,
                notes_access=notes_access,
            ):
                return 1 if notes_access.terminal_failed else 0
            continue
        output.write("Choose a listed number, H, B, M, or Q.\n")
