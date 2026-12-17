"""Suite #23: manually initiated, class-scoped Attention Needed dashboard.

Teacher Home imports this module ONLY after selection 10. No provider is
loaded on menu display. A class, owner selection and an explicit "E" input
are required before using the already-qualified E3B callback path.

This is a read-only-intended, opt-in preview of trusted released providers,
not an OS sandbox or permission to invoke owner actions or update grades.
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import TextIO

from pds_core.classes import list_class_folders
from pds_core.school_years import get_active_school_year
from pds_core.workspace import resolve_workspace_root

from paper_data_suite.attention_artifact_store import (
    managed_attention_artifact_directory,
)
from paper_data_suite.module_attention_dashboard import (
    DashboardObservation,
    DashboardScope,
    DashboardSession,
    start_dashboard_session,
)
from paper_data_suite.module_attention_dashboard_view import _viewport, browse_dashboard
from paper_data_suite.module_attention_installed_custody import (
    InstalledCustody,
    inspect_installed_owner,
)
from paper_data_suite.module_attention_owner_policy import CLASS_ATTENTION_OWNERS
from paper_data_suite.module_attention_rendering import (
    AttentionDisplay,
    format_attention_display,
)
from paper_data_suite.module_attention_selection import (
    class_year_membership,
    selection_paths_available,
)
from paper_data_suite.module_attention_teacher_text import wrapped

_OWNERS = CLASS_ATTENTION_OWNERS
_LABELS = ("ScoreForm", "Quillan", "Concord", "Meridian", "Portia")
_CHOICES = {
    "1": (_OWNERS[0],), "2": (_OWNERS[1],), "3": (_OWNERS[2],),
    "4": _OWNERS[:3], "5": (_OWNERS[3],), "6": (_OWNERS[4],),
    "7": _OWNERS,
}
_MAX_CLASSES = 40
_CLASS_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
_OWNER_REASON = {
    "metadata_unqualified": "registration not qualified",
    "custody_unqualified": "installed release not verified",
    "diagnosis_unqualified": "provider failed compatibility checks",
    "capability_absent": "provider has no attention capability",
    "scope_changed": "selected classroom context changed",
    "provider_failed": "provider failed during evaluation",
    "result_invalid": "provider returned an invalid result",
    "evaluation_unavailable": "provider could not evaluate this class",
    "evaluated_partial": "provider reported incomplete evaluation",
}


@dataclass(frozen=True, slots=True)
class AttentionContext:
    """Only validated Core class identifiers; root never goes to display."""

    root: Path = field(repr=False)
    year: str
    classes: tuple[str, ...]
    unverified_classes: bool = False


@dataclass(frozen=True, slots=True)
class AttentionRun:
    """Bounded status, legacy display and optional minimized observation."""

    code: str
    display: AttentionDisplay | None = field(default=None, repr=False)
    owner_states: tuple[tuple[str, str], ...] = ()
    dashboard: DashboardObservation | None = field(default=None, repr=False)


ContextReader = Callable[[], AttentionContext | None]
AttentionEvaluator = Callable[[Path, str, str, tuple[str, ...]], AttentionRun]
OwnerLaunch = Callable[[str, Callable[[], bool]], bool]
CustodyReader = Callable[[Path, str], InstalledCustody]


def _current_context() -> AttentionContext | None:
    """Read only active Core workspace, open school year and class IDs."""
    try:
        root = resolve_workspace_root()
        if (
            not root.is_absolute()
            or not root.is_dir()
            or root.resolve(strict=True) != root
            or not selection_paths_available(root)
        ):
            return None
        year = get_active_school_year(root)
        if type(year) is not str or not year:
            return None
        folders = list_class_folders(root)
        class_ids: list[str] = []
        unverified = False
        for item in folders:
            if (
                _CLASS_PATTERN.fullmatch(item.class_id) is None
                or not item.class_dir.is_dir()
                or item.class_dir.resolve(strict=True) != item.class_dir
            ):
                return None
            membership = class_year_membership(root, item.class_id, year)
            if membership == "matches":
                class_ids.append(item.class_id)
            elif membership == "unverified":
                unverified = True
        if (
            len(class_ids) > _MAX_CLASSES
            or len(class_ids) != len(set(class_ids))
            or resolve_workspace_root() != root
            or not selection_paths_available(root)
            or get_active_school_year(root) != year
        ):
            return None
        return AttentionContext(root, year, tuple(class_ids), unverified)
    except Exception:
        return None


def _wheelhouse() -> Path:
    configured = os.environ.get("PDS_ATTENTION_WHEELHOUSE")
    return Path(configured) if configured else managed_attention_artifact_directory()


def _evaluate(
    root: Path, year: str, class_id: str, owners: tuple[str, ...]
) -> AttentionRun:
    """Existing B0+E3A+E3B gates remain the only callback authority."""
    from paper_data_suite.module_attention_explicit_evaluation import (
        evaluate_explicit_selected_attention,
    )

    result = evaluate_explicit_selected_attention(
        teacher_confirmed=True,
        wheelhouse=_wheelhouse(),
        workspace_root=root,
        active_school_year=year,
        class_id=class_id,
        requested_owners=owners,
        include_dashboard=True,
    )
    return AttentionRun(
        result.code,
        result.display,
        tuple((row.owner, row.code) for row in result.owners),
        result.dashboard,
    )


def _read_selection(
    source: TextIO, *, maximum: int = 32, raw: bool = False,
) -> str | None:
    """Bounded command input; never echo unsafe teacher-entered strings."""
    try:
        value = source.readline(maximum + 2)
        if not value:
            return None
        if len(value) > maximum + 1 or (
            len(value) > maximum and not value.endswith("\n")
        ):
            # A long fragment must never become a later consent command.
            return "invalid" if value.endswith("\n") else None
        choice = value.strip().lower()
        if not choice.isascii():
            return "invalid"
        return value if raw else choice
    except (OSError, UnicodeError, KeyboardInterrupt, EOFError):
        return None


def _safe_context(value: object) -> bool:
    if type(value) is not AttentionContext:
        return False
    return (
        isinstance(value.root, Path)
        and value.root.is_absolute()
        and value.root != Path(value.root.anchor)
        and ".." not in value.root.parts
        and type(value.year) is str
        and re.fullmatch(r"[0-9]{4}-[0-9]{4}", value.year) is not None
        and type(value.classes) is tuple
        and len(value.classes) <= _MAX_CLASSES
        and type(value.unverified_classes) is bool
        and all(
            type(class_id) is str
            and _CLASS_PATTERN.fullmatch(class_id) is not None
            for class_id in value.classes
        )
        and len(value.classes) == len(set(value.classes))
    )


def _unavailable_owner_reasons(
    run: AttentionRun, selected_owners: tuple[str, ...],
) -> tuple[str, ...]:
    """Fixed reasons only; never echo provider-owned messages or codes."""
    if type(run.owner_states) is not tuple:
        return ()
    seen: set[str] = set()
    reasons: list[str] = []
    for item in run.owner_states:
        if type(item) is not tuple or len(item) != 2:
            continue
        owner, code = item
        if (
            type(owner) is not str or owner not in selected_owners
            or owner not in _OWNERS or owner in seen
            or type(code) is not str
        ):
            continue
        seen.add(owner)
        hint = _OWNER_REASON.get(code)
        if hint is not None:
            label = _LABELS[_OWNERS.index(owner)]
            reasons.append(f" {label}: {hint}; status remains unknown.")
    return tuple(reasons)


def _pause_results(input_stream: TextIO, output: TextIO) -> bool:
    """Keep the report visible until the teacher leaves this screen."""
    output.write("\nM. Teacher Home\nQ. Quit\nSelection: ")
    output.flush()
    choice = _read_selection(input_stream)
    return choice is None or choice == "q"


def _context_observation(reader: ContextReader) -> AttentionContext | None:
    try:
        context = reader()
        return context if _safe_context(context) else None
    except Exception:
        return None


def _scope_current(scope: DashboardScope, reader: ContextReader) -> bool:
    current = _context_observation(reader)
    return (
        current is not None
        and current.root == scope.root
        and current.year == scope.year
        and scope.class_id in current.classes
    )


def _confirm(
    scope: DashboardScope, *, input_stream: TextIO, output: TextIO,
    show_header: Callable[[str], None],
) -> str | None:
    labels = ", ".join(_LABELS[_OWNERS.index(owner)] for owner in scope.owners)
    show_header("Attention Needed — Check classroom work")
    output.write(
        f"{scope.class_id} | {scope.year}\n\n"
        f"Check {labels}?\n"
        "This reads classroom records without changing them.\n"
        "It may take a moment.\n\n"
        "E. Check now\nB. Cancel\nM. Teacher Home\nQ. Quit\nSelection: "
    )
    output.flush()
    return _read_selection(input_stream)


def _run_evaluation(
    scope: DashboardScope, *, output: TextIO, evaluate: AttentionEvaluator,
    read_context: ContextReader,
) -> AttentionRun:
    if not _scope_current(scope, read_context):
        return AttentionRun("scope_refused")
    output.write("\nChecking classroom work in the selected applications...\n")
    output.flush()
    try:
        result = evaluate(scope.root, scope.year, scope.class_id, scope.owners)
        if type(result) is not AttentionRun or type(result.code) is not str:
            return AttentionRun("unavailable")
    except (Exception, KeyboardInterrupt):
        return AttentionRun("unavailable")
    if not _scope_current(scope, read_context):
        return AttentionRun("scope_refused")
    return result


def _new_session(
    run: AttentionRun, scope: DashboardScope,
) -> DashboardSession | None:
    try:
        if (
            type(run.dashboard) is not DashboardObservation
            or run.dashboard.scope != scope
            or run.dashboard.scope_changed
            or run.code not in {"selected_evaluated", "selected_partial"}
        ):
            return None
        return start_dashboard_session(run.dashboard)
    except Exception:
        return None


def _legacy_or_unavailable(
    result: AttentionRun, owners: tuple[str, ...], *,
    input_stream: TextIO, output: TextIO, show_header: Callable[[str], None],
) -> bool:
    """Retain legacy display for existing injected preview callers."""
    show_header("Attention Needed — Results")
    if (
        result.display is None
        or result.dashboard is not None
        or result.code not in {"selected_evaluated", "selected_partial"}
    ):
        output.write(
            "Classroom work could not be checked. No current result is available.\n"
            "Check your classroom selection or application installation.\n"
        )
        return _pause_results(input_stream, output)
    try:
        safe_text = format_attention_display(result.display)
    except Exception:
        output.write(
            "Classroom results could not be displayed. No current result.\n"
        )
        return _pause_results(input_stream, output)
    output.write("\n" + safe_text + "\n")
    if result.code != "selected_evaluated":
        output.write(
            "Evaluation was partial. Unavailable modules have "
            "not been cleared.\n"
        )
        reasons = _unavailable_owner_reasons(result, owners)
        if reasons:
            output.write("Selected-module details:\n")
            for reason in reasons:
                output.write(reason + "\n")
    return _pause_results(input_stream, output)


def run_manual_attention(
    *,
    input_stream: TextIO,
    output: TextIO,
    show_header: Callable[[str], None],
    read_context: ContextReader = _current_context,
    evaluate: AttentionEvaluator = _evaluate,
    owner_launch: OwnerLaunch | None = None,
    custody_reader: CustodyReader = inspect_installed_owner,
    notes_hint: Callable[[], str] | None = None,
    notes_choice: Callable[[str], str | None] | None = None,
) -> bool:
    """One explicit selection at a time; True means leave Suite."""
    try:
        interactive = bool(input_stream.isatty()) and bool(output.isatty())
    except (AttributeError, OSError, ValueError):
        interactive = False
    if not interactive or notes_hint is None or notes_choice is None:
        notes_hint = None
        notes_choice = None

    def confirm(scope: DashboardScope) -> str | None:
        return _confirm(
            scope, input_stream=input_stream, output=output, show_header=show_header,
        )

    def run(scope: DashboardScope) -> AttentionRun:
        return _run_evaluation(
            scope, output=output, evaluate=evaluate, read_context=read_context,
        )

    def refresh(scope: DashboardScope) -> tuple[DashboardSession | None, bool]:
        result = run(scope)
        return _new_session(result, scope), result.code == "scope_refused"

    def open_owner(scope: DashboardScope, owner: str) -> bool:
        if (
            owner_launch is None
            or type(owner) is not str
            or owner not in _OWNERS
            or owner not in scope.owners
            or not _scope_current(scope, read_context)
        ):
            return False

        def guard() -> bool:
            # No producer factory or attention callback. Recheck the exact
            # installed Core/owner payload, then reobserve current context.
            try:
                if not _scope_current(scope, read_context):
                    return False
                custody = custody_reader(_wheelhouse(), owner)
                return (
                    type(custody) is InstalledCustody
                    and custody.payload_matched
                    and custody.examined == ("core", owner)
                    and _scope_current(scope, read_context)
                )
            except (Exception, KeyboardInterrupt):
                return False

        try:
            return owner_launch(owner, guard) is True
        except (Exception, KeyboardInterrupt):
            return False

    while True:
        context = _context_observation(read_context)
        if context is None:
            show_header("Attention Needed")
            output.write(
                "Open a workspace and school year in PDS Core before "
                "checking classroom work.\n"
            )
            return _pause_results(input_stream, output)
        if not context.classes:
            show_header("Attention Needed")
            output.write(
                "No classes are available for this school year. "
                "Review class setup in PDS Core.\n"
            )
            return _pause_results(input_stream, output)
        class_page = 0
        class_capacity = 10
        while True:
            width, height = _viewport(output)
            prefix = [
                "", "See what needs review in your classroom.",
                f"School year: {context.year}",
            ]
            if context.unverified_classes:
                prefix.append(
                    "Some classes are unavailable because their school year "
                    "could not be confirmed. Review their class setup in PDS Core."
                )
            prefix.extend(["", "Choose a class:"])
            overhead = len(wrapped(prefix, width)) + 8
            row_cost = max(
                len(wrapped([f"{index}. {name}"], width))
                for index, name in enumerate(context.classes, 1)
            )
            new_capacity = max(1, min(10, (height - overhead) // row_cost))
            if new_capacity != class_capacity:
                class_page = class_page * class_capacity // new_capacity
                class_capacity = new_capacity
            pages = (len(context.classes) + class_capacity - 1) // class_capacity
            class_page = min(class_page, pages - 1)
            start = class_page * class_capacity
            visible = context.classes[start:start + class_capacity]
            lines = prefix + [
                f"{index}. {name}" for index, name in enumerate(visible, start + 1)
            ]
            if pages > 1:
                lines.append(f"Page {class_page + 1} of {pages}")
            if class_page + 1 < pages:
                lines.append("N. Next page")
            if class_page > 0:
                lines.append("P. Previous page")
            lines.extend(["M. Teacher Home", "Q. Quit"])
            show_header("Attention Needed")
            output.write("\n".join(wrapped(lines, width)) + "\nSelection: ")
            output.flush()
            selected = _read_selection(input_stream)
            if selected is None or selected == "q":
                return True
            if selected in {"", "b", "m"}:
                return False
            if selected in {"n", "p"}:
                target = class_page + (1 if selected == "n" else -1)
                if 0 <= target < pages:
                    class_page = target
                continue
            if (
                not selected.isdecimal()
                or not start < int(selected) <= start + len(visible)
            ):
                output.write("No class selected; no check was started.\n")
                return False
            class_id = context.classes[int(selected) - 1]
            break
        while True:
            show_header("Attention Needed — Choose applications")
            output.write(
                f"{class_id} | {context.year}\n\n"
                "Which applications would you like to check?\n\n"
                "1. ScoreForm — answer-sheet assessments\n"
                "2. Quillan — written work and feedback\n"
                "3. Concord — group activities\n"
                "4. Assessment, writing and group work\n"
                "   (ScoreForm, Quillan and Concord)\n"
                "5. Meridian — grades and reporting\n"
                "6. Portia — student support\n"
                "7. All five classroom applications\n\n"
                "Vitrine is not yet supported in Attention Needed.\n\n"
                "B. Back to classes\nM. Teacher Home\nQ. Quit\nSelection: "
            )
            output.flush()
            owner_choice = _read_selection(input_stream)
            if owner_choice is None or owner_choice == "q":
                return True
            if owner_choice == "m":
                return False
            if owner_choice in {"", "b"}:
                break
            if owner_choice not in _CHOICES:
                output.write("No application selected; no check was started.\n")
                return False
            owners = _CHOICES[owner_choice]
            scope = DashboardScope(context.root, context.year, class_id, owners)
            confirmed = confirm(scope)
            if confirmed is None or confirmed == "q":
                return True
            if confirmed == "m":
                return False
            if confirmed != "e":
                output.write("Cancelled. No new check was started.\n")
                if confirmed in {"", "b"}:
                    continue
                return False
            result = run(scope)
            session = _new_session(result, scope)
            if session is None:
                return _legacy_or_unavailable(
                    result, owners, input_stream=input_stream,
                    output=output, show_header=show_header,
                )
            destination = browse_dashboard(
                session, read_choice=lambda: _read_selection(input_stream),
                output=output, show_header=show_header,
                scope_current=lambda scope: _scope_current(scope, read_context),
                confirm=confirm, refresh=refresh,
                open_owner=open_owner if owner_launch is not None else None,
                notes_hint=notes_hint, notes_choice=notes_choice,
                read_raw_choice=lambda: _read_selection(input_stream, raw=True),
            )
            if destination == "select":
                break
            return destination == "quit"
