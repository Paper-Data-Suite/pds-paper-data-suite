"""Suite #21 MVP: manually initiated, class-scoped Attention Needed view.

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
from paper_data_suite.module_attention_owner_policy import CLASS_ATTENTION_OWNERS
from paper_data_suite.module_attention_rendering import (
    AttentionDisplay,
    format_attention_display,
)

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


@dataclass(frozen=True, slots=True)
class AttentionRun:
    """Bounded status and privacy-redacted six-row display."""

    code: str
    display: AttentionDisplay | None = field(default=None, repr=False)
    owner_states: tuple[tuple[str, str], ...] = ()


ContextReader = Callable[[], AttentionContext | None]
AttentionEvaluator = Callable[[Path, str, str, tuple[str, ...]], AttentionRun]


def _current_context() -> AttentionContext | None:
    """Read only active Core workspace, open school year and class IDs."""
    try:
        root = resolve_workspace_root()
        if (
            not root.is_absolute()
            or not root.is_dir()
            or root.resolve(strict=True) != root
        ):
            return None
        year = get_active_school_year(root)
        if type(year) is not str or not year:
            return None
        folders = list_class_folders(root)
        if len(folders) > _MAX_CLASSES:
            return None
        class_ids: list[str] = []
        for item in folders:
            if (
                _CLASS_PATTERN.fullmatch(item.class_id) is None
                or not item.class_dir.is_dir()
                or item.class_dir.resolve(strict=True) != item.class_dir
            ):
                return None
            class_ids.append(item.class_id)
        if len(class_ids) != len(set(class_ids)):
            return None
        return AttentionContext(root, year, tuple(class_ids))
    except Exception:
        return None


def _evaluate(
    root: Path, year: str, class_id: str, owners: tuple[str, ...]
) -> AttentionRun:
    """Existing B0+E3A+E3B gates remain the only callback authority."""
    from paper_data_suite.module_attention_explicit_evaluation import (
        evaluate_explicit_selected_attention,
    )

    configured = os.environ.get("PDS_ATTENTION_WHEELHOUSE")
    wheelhouse = (
        Path(configured)
        if configured
        else managed_attention_artifact_directory()
    )
    result = evaluate_explicit_selected_attention(
        teacher_confirmed=True,
        wheelhouse=wheelhouse,
        workspace_root=root,
        active_school_year=year,
        class_id=class_id,
        requested_owners=owners,
    )
    return AttentionRun(
        result.code,
        result.display,
        tuple((row.owner, row.code) for row in result.owners),
    )


def _read_selection(source: TextIO, *, maximum: int = 32) -> str | None:
    """Bounded command input; never echo unsafe teacher-entered strings."""
    try:
        value = source.readline(maximum + 2)
        if not value:
            return None
        if len(value) > maximum + 1:
            return ""
        choice = value.strip().lower()
        return choice if choice.isascii() else ""
    except (OSError, UnicodeError, KeyboardInterrupt, EOFError):
        return None


def _safe_context(value: object) -> bool:
    if not isinstance(value, AttentionContext):
        return False
    return (
        isinstance(value.root, Path)
        and value.root.is_absolute()
        and type(value.year) is str
        and re.fullmatch(r"\d{4}-\d{4}", value.year) is not None
        and type(value.classes) is tuple
        and 0 < len(value.classes) <= _MAX_CLASSES
        and len(value.classes) == len(set(value.classes))
        and all(
            type(class_id) is str
            and _CLASS_PATTERN.fullmatch(class_id) is not None
            for class_id in value.classes
        )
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
    output.write("\nEnter / B / M: Teacher Home   Q: Quit Suite\nSelection: ")
    output.flush()
    choice = _read_selection(input_stream)
    return choice is None or choice == "q"


def run_manual_attention(
    *,
    input_stream: TextIO,
    output: TextIO,
    show_header: Callable[[str], None],
    read_context: ContextReader = _current_context,
    evaluate: AttentionEvaluator = _evaluate,
) -> bool:
    """Return True only if user explicitly asks to quit Teacher Home."""
    show_header("Attention Needed")
    output.write(
        "\nManual class review — nothing is evaluated on entry.\n"
        "Select a class and module. Confirm only when you want to read\n"
        "that class's attention status. No module actions will be run.\n\n"
    )
    try:
        context = read_context()
    except Exception:
        context = None
    if not _safe_context(context):
        output.write(
            "No usable current Core school year and class list.\n"
            "Open your workspace and school year in Core first.\n"
        )
        return False
    assert isinstance(context, AttentionContext)

    output.write(f"School year: {context.year}\nClass:\n")
    for index, class_id in enumerate(context.classes, 1):
        output.write(f" {index}. {class_id}\n")
    output.write(" B. Cancel\nSelection: ")
    output.flush()
    selected = _read_selection(input_stream)
    if selected is None:
        return True
    if selected == "q":
        return True
    if selected == "b":
        return False
    if (
        not selected.isdecimal()
        or not 1 <= int(selected) <= len(context.classes)
    ):
        output.write("No class selected; no evaluation started.\n")
        return False
    class_id = context.classes[int(selected) - 1]

    show_header("Attention Needed — Select Module")
    output.write(
        f"\nClass: {class_id} ({context.year})\n"
        "\nModule:\n 1. ScoreForm\n 2. Quillan\n 3. Concord\n"
        " 4. All three (ScoreForm, Quillan, Concord)\n"
        " 5. Meridian\n 6. Portia\n 7. All five class providers\n"
        " Vitrine: not available for class-scoped attention.\n"
        " B. Cancel\nSelection: "
    )
    output.flush()
    owner_choice = _read_selection(input_stream)
    if owner_choice is None:
        return True
    if owner_choice == "q":
        return True
    if owner_choice == "b":
        return False
    if owner_choice not in _CHOICES:
        output.write("No module selected; no evaluation started.\n")
        return False
    owners = _CHOICES[owner_choice]
    labels = ", ".join(_LABELS[_OWNERS.index(owner)] for owner in owners)

    show_header("Attention Needed — Confirm")
    output.write(
        f"\nReview: {context.year} / {class_id} / {labels}\n"
        "This will read the selected classroom's module records.\n"
        "Type E to evaluate once; Enter or B cancels.\nConfirmation: "
    )
    output.flush()
    confirmed = _read_selection(input_stream)
    if confirmed is None:
        return True
    if confirmed == "q":
        return True
    if confirmed != "e":
        output.write("Cancelled. No attention evaluation started.\n")
        return False

    output.write("\nChecking selected modules...\n")
    output.flush()
    try:
        result = evaluate(context.root, context.year, class_id, owners)
        if not isinstance(result, AttentionRun):
            raise ValueError("invalid attention run")
    except Exception:
        result = AttentionRun("unavailable")
    show_header("Attention Needed — Results")
    if result.display is None:
        output.write(
            "Attention evaluation unavailable or installation unqualified.\n"
            "Check the official Core and module installation; "
            "no empty/clear result is implied.\n"
        )
        return _pause_results(input_stream, output)
    try:
        safe_text = format_attention_display(result.display)
    except Exception:
        output.write(
            "Attention results could not be displayed safely. "
            "No clear status is implied.\n"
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
