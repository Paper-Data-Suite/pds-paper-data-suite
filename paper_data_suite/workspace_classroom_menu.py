"""Suite #53: in-process handoff to Core's released classroom menu."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TextIO
from uuid import uuid4

from paper_data_suite.teacher_experience_contracts import ClassroomMenuInterface


@dataclass(frozen=True, slots=True)
class ClassroomReturn:
    quit_suite: bool = False
    lines: tuple[str, ...] = ()


_UNCERTAIN = ClassroomReturn(lines=(
    "The classroom menu did not return a valid outcome.",
    "Changes may have been made. Inspect authoritative Core state before retrying.",
))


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
            or len(message) > 1000 or not message.isprintable()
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
        return ClassroomReturn(quit_suite=exit_kind == "quit", lines=tuple(lines))
    except (Exception, KeyboardInterrupt):
        return _UNCERTAIN
