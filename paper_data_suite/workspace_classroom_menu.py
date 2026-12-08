"""Suite #53: in-process handoff to Core's released classroom menu."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from importlib import import_module
from typing import TextIO

from paper_data_suite.shared_teacher_menu import (
    inspect_shared_return_context,
    invoke_shared_menu,
)
from paper_data_suite.teacher_experience_contracts import ClassroomMenuInterface


@dataclass(frozen=True, slots=True)
class ClassroomReturn:
    quit_suite: bool = False
    lines: tuple[str, ...] = ()
    workspace_may_have_changed: bool = False


def invoke_classroom_menu(
    interface: ClassroomMenuInterface,
    *,
    input_stream: TextIO,
    output: TextIO,
    interactive: bool,
) -> ClassroomReturn:
    """Preserve the established classroom return contract."""
    result = invoke_shared_menu(
        context=interface.context,
        invoke=interface.invoke,
        menu_label="classroom",
        allowed_scopes=frozenset({
            "workspace", "school_year", "class", "roster", "standards", "notes",
        }),
        input_stream=input_stream,
        output=output,
        interactive=interactive,
    )
    return ClassroomReturn(
        quit_suite=result.quit_suite,
        lines=result.lines,
        workspace_may_have_changed=result.workspace_may_have_changed,
    )


def inspect_classroom_return_context(
    outcome: ClassroomReturn,
    *,
    importer: Callable[[str], object] = import_module,
) -> tuple[str, ...]:
    """Resolve fresh Core workspace and school-year context."""
    return inspect_shared_return_context(
        workspace_may_have_changed=outcome.workspace_may_have_changed,
        require_school_year=True,
        importer=importer,
    )
