"""Suite #54: use Core's released Notes menu without copying its records."""

from __future__ import annotations

from collections.abc import Callable
from importlib import import_module
from typing import TextIO

from paper_data_suite.shared_teacher_menu import (
    SharedMenuReturn,
    inspect_shared_return_context,
    invoke_shared_menu,
)
from paper_data_suite.teacher_experience_contracts import NotesMenuInterface


def invoke_notes_menu(
    interface: NotesMenuInterface,
    *,
    input_stream: TextIO,
    output: TextIO,
    interactive: bool,
) -> SharedMenuReturn:
    """Use an unpinned default context; only Notes changes are admissible."""
    return invoke_shared_menu(
        context=interface.context,
        invoke=interface.invoke,
        menu_label="Notes",
        allowed_scopes=frozenset({"notes"}),
        input_stream=input_stream,
        output=output,
        interactive=interactive,
    )


def inspect_notes_return_context(
    outcome: SharedMenuReturn,
    *,
    importer: Callable[[str], object] = import_module,
) -> tuple[str, ...]:
    """Resolve effective workspace afresh; Notes needs no active school year."""
    return inspect_shared_return_context(
        workspace_may_have_changed=outcome.workspace_may_have_changed,
        require_school_year=False,
        importer=importer,
    )
