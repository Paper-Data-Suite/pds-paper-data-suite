"""Suite #53: in-process handoff to Core's released classroom menu."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from importlib import import_module
from pathlib import Path
from typing import TextIO
from uuid import uuid4

from paper_data_suite.teacher_experience_contracts import ClassroomMenuInterface


@dataclass(frozen=True, slots=True)
class ClassroomReturn:
    quit_suite: bool = False
    lines: tuple[str, ...] = ()
    workspace_may_have_changed: bool = False


_UNCERTAIN = ClassroomReturn(
    lines=(
        "The classroom menu did not return a valid outcome.",
        "Changes may have been made. Inspect authoritative Core state before retrying.",
    ),
    workspace_may_have_changed=True,
)


def invoke_classroom_menu(
    interface: ClassroomMenuInterface,
    *,
    input_stream: TextIO,
    output: TextIO,
    interactive: bool,
) -> ClassroomReturn:
    """Return a bounded presentation result; never write or replay Core data."""
    if not interactive:
        return ClassroomReturn(lines=("An interactive terminal is required.",))
    token = uuid4().hex
    context = interface.context
    try:
        request_type = getattr(context, "SharedTeacherMenuRequest")
        request = request_type(
            caller_application="Paper Data Suite", return_token=token,
        )
    except Exception:
        return ClassroomReturn(lines=("Core classroom request could not be created.",))
    try:
        result = interface.invoke(
            request,
            read_line=input_stream.readline,
            output=output,
            interactive=True,
            error_output=output,
        )
        result_type = getattr(context, "SharedTeacherMenuResult")
        exit_type = getattr(context, "TeacherMenuExit")
        durability_type = getattr(context, "TeacherDurability")
        scope_type = getattr(context, "TeacherChangeScope")
        if not isinstance(result, result_type) or result.return_token != token:
            return _UNCERTAIN
        if not isinstance(result.exit, exit_type) or not isinstance(
            result.durability, durability_type
        ):
            return _UNCERTAIN
        scopes = result.change_scopes
        if type(scopes) is not frozenset or not all(
            isinstance(scope, scope_type) for scope in scopes
        ):
            return _UNCERTAIN
        exit_kind = result.exit.value
        durability = result.durability.value
        if exit_kind not in {
            "back", "main_menu", "quit", "cancelled", "unavailable", "failed"
        } or durability not in {
            "no_change", "committed", "partial", "indeterminate"
        }:
            return _UNCERTAIN
        if (durability == "no_change") != (not scopes):
            return _UNCERTAIN
        if exit_kind == "unavailable" and durability != "no_change":
            return _UNCERTAIN
        # Core's result message is a public teacher-safe summary. Never emit
        # malformed strings, control characters or the private return token.
        message = result.message
        if (
            type(message) is not str or not message.strip()
            or len(message) > 512 or not message.isprintable()
            or token in message
        ):
            return _UNCERTAIN
        if durability == "no_change" and exit_kind in {"back", "main_menu", "quit"}:
            return ClassroomReturn(quit_suite=exit_kind == "quit")
        allowed_scopes = {"workspace", "school_year", "class", "roster",
                          "standards", "notes"}
        if any(scope.value not in allowed_scopes for scope in scopes):
            return _UNCERTAIN
        labels = ", ".join(sorted(scope.value for scope in scopes))
        lines = [message, "Durability: " + durability.replace("_", " ")]
        if labels:
            lines.append("Affected Core scopes: " + labels)
        if durability in {"partial", "indeterminate"}:
            lines.append("Inspect authoritative Core state before retrying.")
        # Home has no cached class/student/work selection. Its next iteration
        # rebuilds the inventory, and each consequential workflow independently
        # resolves current workspace/context; no Core result grants permission.
        return ClassroomReturn(
            quit_suite=exit_kind == "quit", lines=tuple(lines),
            workspace_may_have_changed="workspace" in {scope.value for scope in scopes},
        )
    except (Exception, KeyboardInterrupt):
        return _UNCERTAIN



def inspect_classroom_return_context(
    outcome: ClassroomReturn,
    *,
    importer: Callable[[str], object] = import_module,
) -> tuple[str, ...]:
    """Resolve fresh Core context without retaining paths or reading rosters.

    Home owns no selected class, student or work item. Attention and paper
    workflows obtain their own fresh context when explicitly selected; module
    launches start a new foreground process. This check is a status notice,
    not authorization for those operations.
    """
    try:
        workspace = importer("pds_core.workspace")
        status = getattr(workspace, "inspect_workspace_root")()
        root = status.root
        source = status.source
        if not (
            isinstance(root, Path)
            and root.is_absolute()
            and type(source) is str
            and source in {"environment", "saved_config", "default", "explicit"}
            and type(status.exists) is bool
            and type(status.is_dir) is bool
        ):
            raise ValueError("invalid Core workspace observation")
        notices: list[str] = []
        if outcome.workspace_may_have_changed and source == "environment":
            notices.append(
                "The active workspace is still determined by the environment "
                "override, not the saved preference."
            )
        if not status.exists or not status.is_dir:
            notices.append(
                "The resolved workspace is unavailable. Review workspace settings "
                "before classroom work."
            )
        else:
            years = importer("pds_core.school_years")
            year = getattr(years, "get_active_school_year")(root)
            if year is None:
                notices.append(
                    "No active school year. Open a school year before "
                    "year-dependent classroom work."
                )
            elif not isinstance(year, str) or not year.strip():
                raise ValueError("invalid Core school-year observation")
        return tuple(notices)
    except (Exception, KeyboardInterrupt):
        return (
            "Current Core context could not be confirmed. Review workspace and "
            "school-year settings before classroom work.",
        )
