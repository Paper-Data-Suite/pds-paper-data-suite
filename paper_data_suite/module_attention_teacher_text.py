"""Suite #23 teacher-facing text, with no I/O or application authority.

Callers supply only a validated, minimized dashboard observation/page.
Formatting and viewport measurement do not inspect providers or files.
"""
from __future__ import annotations

from datetime import datetime
from textwrap import wrap
from typing import TYPE_CHECKING

from paper_data_suite.module_attention_teacher_vocabulary import teacher_label

if TYPE_CHECKING:
    from paper_data_suite.module_attention_dashboard import (
        DashboardItem,
        DashboardPage,
        DashboardSession,
    )

STATUS = {
    "evaluated_empty": "No items reported",
    "evaluated_items": "Items reported",
    "evaluated_partial": "Check incomplete",
    "not_evaluated": "Not checked",
    "deferred": "Not supported in this dashboard",
    "metadata_unqualified": "Application registration could not be verified",
    "custody_unqualified": "Installed application could not be verified",
    "diagnosis_unqualified": "Application compatibility could not be verified",
    "capability_absent": "Application does not support this check",
    "scope_changed": "Classroom selection changed",
    "provider_failed": "Application check failed",
    "result_invalid": "Application returned unusable results",
    "evaluation_unavailable": "Application could not check this class",
}
_REASONS = {
    "metadata_unqualified": "Check the installation using Suite diagnostic tools.",
    "custody_unqualified": "Check the installation using Suite diagnostic tools.",
    "diagnosis_unqualified": "Check compatibility using Suite diagnostic tools.",
    "capability_absent": "This version cannot provide an attention report.",
    "provider_failed": "Check again. Review the application if the problem continues.",
    "result_invalid": "Check again. Review the application if the problem continues.",
    "evaluation_unavailable": "Open the application from Teacher Home to review records.",
    "scope_changed": "Choose a class and check again.",
}


def last_checked(instant: datetime) -> str:
    try:
        local = instant.astimezone()
    except (OSError, OverflowError, ValueError):
        local = instant
    offset = local.strftime("%z")
    zone = f"UTC{offset[:3]}:{offset[3:5]}" if len(offset) == 5 else "UTC"
    return local.strftime("%b %d, %Y, %I:%M %p").replace(" 0", " ") + f" ({zone})"


def wrapped(lines: list[str], width: int) -> list[str]:
    """Preserve every character of validated long labels and identifiers."""
    result: list[str] = []
    width = max(12, width)
    for line in lines:
        result.extend(wrap(
            line, width=width, subsequent_indent="  ",
            break_long_words=True, break_on_hyphens=False,
            replace_whitespace=False,
        ) or [""])
    return result


def heading(session: DashboardSession) -> str:
    scope = session.observation.scope
    return f"Attention Needed — {scope.class_id} | {scope.year}"


def count_text(item: DashboardItem) -> str:
    return "Count not provided" if item.count is None else f"{item.count} reported"


def owner_name(session: DashboardSession, owner: str) -> str:
    return next(row.name for row in session.observation.rows if row.owner == owner)


def category_label(session: DashboardSession, label: str) -> str:
    """Distinguish different admitted categories with the same new wording."""
    title = teacher_label(label)
    candidates = {
        item.label for row in session.observation.rows for item in row.items
        if teacher_label(item.label) == title
    }
    if len(candidates) <= 1:
        return title
    applications = [
        row.name for row in session.observation.rows
        if any(item.label == label for item in row.items)
    ]
    return title + " — " + ", ".join(applications)


def overview_lines(
    session: DashboardSession, page: DashboardPage, *, notes: str = "",
    feedback: str = "",
) -> list[str]:
    observed = session.observation
    complete = observed.evaluated_count
    selected = observed.selected_count
    incomplete_rows = [row for row in observed.rows if row.state == "evaluated_partial"]
    incomplete = [row.name for row in incomplete_rows]
    incomplete_ids = {row.owner for row in incomplete_rows}
    failed = [
        row.name for row in observed.rows
        if row.selected and row.state not in {
            "evaluated_empty", "evaluated_items", "evaluated_partial",
        }
    ]
    unchecked = [row.name for row in observed.rows if row.state == "not_evaluated"]
    empty = [row.name for row in observed.rows if row.state == "evaluated_empty"]
    checked = [
        row.name for row in observed.rows
        if row.state in {"evaluated_empty", "evaluated_items"}
    ]
    has_items = any(row.items for row in observed.rows)
    filtered = any(
        value is not None for value in (
            session.owner_filter, session.category_filter, session.state_filter,
        )
    )
    lines = [f"Last checked: {last_checked(observed.observed_at)}"]
    if feedback:
        lines.append(feedback)
    if session.stale:
        lines.append("Results may be out of date. Check again before opening an app.")
    if complete != selected:
        lines.append("Some work could not be checked. Results may be incomplete.")
    if filtered:
        if session.owner_filter is not None:
            lines.append("Application: " + owner_name(session, session.owner_filter))
        if session.category_filter is not None:
            lines.append(
                "Kind of work: " + category_label(session, session.category_filter)
            )
        if session.state_filter is not None:
            lines.append("Check status: " + STATUS[session.state_filter])
    if page.items:
        lines.append(
            "Previously reported" if session.stale else "Items to review (choose a number)"
        )
        for position, item in enumerate(page.items, 1):
            prefix = "" if session.stale else f"{position}. "
            line = (
                f"{prefix}{owner_name(session, item.owner)} — "
                f"{teacher_label(item.label)} ({count_text(item)})"
            )
            if item.owner in incomplete_ids:
                line += " — check incomplete"
            lines.append(line)
    elif has_items:
        lines.append("No items match these filters.")
    elif incomplete:
        lines.append("No items reported in checked records. Work may still need review.")
    elif complete == 0:
        lines.append("No selected application could be checked. No current result.")
    elif failed:
        lines.append("No items reported by checked applications. Other work is unknown.")
    else:
        lines.append("No items reported for review.")
    if page.page_count > 1:
        lines.append(f"Page {page.page_index + 1} of {page.page_count}")
    if complete == selected == observed.supported_count:
        lines.append("All five classroom applications checked.")
        if not has_items:
            lines.append(", ".join(checked))
        elif empty:
            lines.append("No items reported: " + ", ".join(empty))
    elif complete == selected:
        lines.append(", ".join(checked) + " checked.")
        if empty and has_items:
            lines.append("No items reported: " + ", ".join(empty))
    else:
        lines.append(
            f"{complete} of {selected} selected applications checked completely."
        )
        if empty:
            lines.append("No items reported: " + ", ".join(empty))
    if incomplete:
        lines.append("Incomplete: " + ", ".join(incomplete))
    if failed:
        lines.append("Could not check: " + ", ".join(failed))
    if unchecked:
        lines.append("Not checked: " + ", ".join(unchecked))
    lines.extend(["Vitrine is not yet supported in Attention Needed.", ""])
    if page.page_index + 1 < page.page_count:
        lines.append("N. Next page")
    if page.page_index > 0:
        lines.append("P. Previous page")
    if has_items:
        lines.append("F. Filter items")
    if filtered:
        lines.append("C. Clear filters")
    lines.extend(["R. Check again", "D. Check details"])
    if notes:
        lines.extend(notes.splitlines())
    lines.extend([
        "B. Choose another class or application", "M. Teacher Home", "Q. Quit",
    ])
    return lines


def details_lines(session: DashboardSession) -> list[str]:
    observed = session.observation
    lines = [f"Last checked: {last_checked(observed.observed_at)}", ""]
    if session.stale:
        lines.append("These results may be out of date.")
    for row in observed.rows:
        if row.state == "evaluated_partial":
            status = (
                "Check incomplete; items reported" if row.items
                else "Check incomplete; no items reported"
            )
            lines.extend([
                f"{row.name}: {status}",
                "  Some records could not be checked.",
                f"  Open {row.name} from Teacher Home to review classroom records.",
            ])
        elif row.state in _REASONS:
            lines.extend([
                f"{row.name}: Could not check", "  " + STATUS[row.state] + ".",
                "  " + _REASONS[row.state],
            ])
        else:
            lines.append(f"{row.name}: {STATUS[row.state]}")
    lines.extend([
        "", "Counts describe work reported by each application.",
        "They are not a count of students or a combined total.", "",
        "B. Back to results", "M. Teacher Home", "Q. Quit",
    ])
    return lines
