"""Issue #23 B2: bounded dashboard terminal presentation and navigation.

Only validated minimized observations are rendered. Injected callbacks are
explicit read/confirm boundaries; page and filter operations are pure.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from typing import Literal, TextIO

from paper_data_suite.module_attention_dashboard import (
    DashboardItem,
    DashboardPage,
    DashboardScope,
    DashboardSession,
    dashboard_categories,
    dashboard_page,
    filter_dashboard,
    mark_dashboard_stale,
    move_dashboard_page,
    resize_dashboard_page,
    resolve_dashboard_item,
)
from paper_data_suite.module_attention_teacher_text import (
    STATUS,
    category_label,
    count_text,
    details_lines,
    heading,
    overview_lines,
    owner_name,
    wrapped,
)
from paper_data_suite.module_attention_teacher_vocabulary import (
    teacher_guidance,
    teacher_label,
)

Navigation = Literal["home", "quit", "select", "back"]
ReadChoice = Callable[[], str | None]
ShowHeader = Callable[[str], None]
# Scope refusal is distinct from a same-scope evaluation failure.
Refresh = Callable[[DashboardScope], tuple[DashboardSession | None, bool]]
OpenOwner = Callable[[DashboardScope, str], bool]
NotesChoice = Callable[[str], str | None]
_FILTER_PAGE_SIZE = 5


def _viewport(output: TextIO) -> tuple[int, int]:
    try:
        size = os.get_terminal_size(output.fileno())
        return max(12, size.columns), max(1, size.lines)
    except (AttributeError, OSError, ValueError):
        return 80, 24


def _fit_page(
    session: DashboardSession, width: int, height: int, *,
    notes: str, feedback: str,
) -> DashboardSession:
    # Reserve actual header and prompt rows. Test all pages at each size,
    # including middle-page controls; keep one stable capacity per view.
    for size in range(5, 0, -1):
        candidate = resize_dashboard_page(session, size)
        pages = dashboard_page(candidate).page_count
        for index in range(pages):
            sample = move_dashboard_page(candidate, index)
            page = dashboard_page(sample)
            lines = ["Paper Data Suite", heading(sample), *overview_lines(
                sample, page, notes=notes, feedback=feedback,
            ), "Selection: "]
            if len(wrapped(lines, width)) > height:
                break
        else:
            return candidate
    return resize_dashboard_page(session, 1)


def _write_dashboard(
    session: DashboardSession, page: DashboardPage, output: TextIO,
    *, width: int, notes: str = "", feedback: str = "",
) -> None:
    output.write("\n".join(wrapped(
        overview_lines(session, page, notes=notes, feedback=feedback), width,
    )) + "\n")


def _show_details(
    session: DashboardSession, *, read_choice: ReadChoice, output: TextIO,
    show_header: ShowHeader,
) -> Navigation:
    scope = session.observation.scope
    index = 0
    capacity = 1
    feedback = ""
    while True:
        width, height = _viewport(output)
        prefix = wrapped([f"{scope.class_id} | {scope.year}"], width)
        content = wrapped(details_lines(session)[:-3], width)
        new_capacity = max(1, height - len(prefix) - 10)
        if capacity != new_capacity:
            index = index * capacity // new_capacity
            capacity = new_capacity
        pages = max(1, (len(content) + capacity - 1) // capacity)
        index = min(index, pages - 1)
        start = index * capacity
        lines = prefix + content[start:start + capacity]
        if pages > 1:
            lines.append(f"Page {index + 1} of {pages}")
        if index + 1 < pages:
            lines.append("N. Next page")
        if index > 0:
            lines.append("P. Previous page")
        if feedback:
            lines.append(feedback)
        lines.extend(["B. Back to results", "M. Teacher Home", "Q. Quit"])
        show_header("Attention Needed — Check details")
        output.write("\n".join(wrapped(lines, width)) + "\nSelection: ")
        output.flush()
        choice = read_choice()
        if choice is None or choice == "q":
            return "quit"
        if choice == "m":
            return "home"
        if choice in {"", "b"}:
            return "back"
        if choice in {"n", "p"}:
            target = index + (1 if choice == "n" else -1)
            if 0 <= target < pages:
                index = target
                feedback = ""
            else:
                feedback = "No further page in that direction."
        else:
            feedback = "Choose a listed command."


def _choose_filter_value(
    options: tuple[tuple[str, str], ...], *, title: str,
    read_choice: ReadChoice, output: TextIO, show_header: ShowHeader,
) -> tuple[str | None, Navigation]:
    index = 0
    capacity = _FILTER_PAGE_SIZE
    feedback = ""
    while True:
        width, height = _viewport(output)
        # Bound wrapping without hiding any choice or the navigation.
        row_cost = max(
            (len(wrapped([f"5. {label}"], width)) for _, label in options),
            default=1,
        )
        next_capacity = max(1, min(_FILTER_PAGE_SIZE, (height - 11) // row_cost))
        if next_capacity != capacity:
            index = index * capacity // next_capacity
            capacity = next_capacity
        pages = max(1, (len(options) + capacity - 1) // capacity)
        index = min(index, pages - 1)
        start = index * capacity
        visible = options[start:start + capacity]
        show_header(title)
        lines = [feedback] if feedback else []
        if pages > 1:
            lines.append(f"Page {index + 1} of {pages}")
        lines.append("0. Any")
        for position, (_, label) in enumerate(visible, 1):
            lines.append(f"{position}. {label}")
        if index + 1 < pages:
            lines.append("N. Next page")
        if index > 0:
            lines.append("P. Previous page")
        lines.extend(["B. Back", "M. Teacher Home", "Q. Quit"])
        output.write("\n".join(wrapped(lines, width)) + "\nSelection: ")
        output.flush()
        choice = read_choice()
        if choice is None or choice == "q":
            return None, "quit"
        if choice == "m":
            return None, "home"
        if choice in {"", "b"}:
            return None, "back"
        if choice == "0":
            return None, "select"
        if choice in {"n", "p"}:
            target = index + (1 if choice == "n" else -1)
            if 0 <= target < pages:
                index = target
                feedback = ""
            else:
                feedback = "No further filter choices in that direction."
        elif choice.isdecimal() and 1 <= int(choice) <= len(visible):
            return visible[int(choice) - 1][0], "select"
        else:
            feedback = "Choose a listed filter value or navigation command."


def _filter_menu(
    session: DashboardSession, *, read_choice: ReadChoice, output: TextIO,
    show_header: ShowHeader,
) -> tuple[DashboardSession, Navigation]:
    while True:
        show_header("Attention Needed — Filter items")
        output.write(
            "1. Application\n2. Kind of work\n3. Check status\n"
            "B. Back to results\nM. Teacher Home\nQ. Quit\nSelection: "
        )
        output.flush()
        choice = read_choice()
        if choice is None or choice == "q":
            return session, "quit"
        if choice == "m":
            return session, "home"
        if choice == "1":
            title = "Attention Needed — Filter by application"
            options = tuple((row.owner, row.name) for row in session.observation.rows)
        elif choice == "2":
            title = "Attention Needed — Filter by kind of work"
            options = tuple(
                (label, category_label(session, label))
                for label in dashboard_categories(session)
            )
        elif choice == "3":
            title = "Attention Needed — Filter by check status"
            options = tuple(dict.fromkeys(
                (row.state, STATUS[row.state]) for row in session.observation.rows
            ))
        else:
            return session, "back"
        value, destination = _choose_filter_value(
            options, title=title, read_choice=read_choice, output=output,
            show_header=show_header,
        )
        if destination == "back":
            continue
        if destination != "select":
            return session, destination
        return filter_dashboard(
            session,
            owner=value if choice == "1" else session.owner_filter,
            category=value if choice == "2" else session.category_filter,
            state=value if choice == "3" else session.state_filter,
        ), "back"


def _item_detail(
    session: DashboardSession, item: DashboardItem, *, read_choice: ReadChoice,
    output: TextIO, show_header: ShowHeader,
    scope_current: Callable[[DashboardScope], bool],
    open_owner: OpenOwner | None,
) -> tuple[Navigation, bool, str]:
    name = owner_name(session, item.owner)
    scope = session.observation.scope
    detail_feedback = ""
    while True:
        show_header("Attention Needed — Review item")
        lines = [
            f"{scope.class_id} | {scope.year}", "", name,
            f"{teacher_label(item.label)} ({count_text(item)})", "", "What to do",
            teacher_guidance(item.guidance, name),
            "This summary does not identify individual work.", "",
        ]
        if open_owner is not None:
            lines.append(f"O. Open {name}")
        if detail_feedback:
            lines.append(detail_feedback)
        lines.extend(["B. Back to results", "M. Teacher Home", "Q. Quit"])
        output.write("\n".join(wrapped(lines, _viewport(output)[0])) + "\nSelection: ")
        output.flush()
        choice = read_choice()
        if choice is None or choice == "q":
            return "quit", False, ""
        if choice == "m":
            return "home", False, ""
        if choice in {"", "b"}:
            return "back", False, ""
        if choice == "o" and open_owner is not None:
            if session.stale or not scope_current(scope):
                output.write(
                    "Classroom context changed. Prior observation discarded.\n"
                )
                return "home", False, ""
            show_header(f"Attention Needed — Open {name}")
            output.write(
                f"{scope.class_id} | {scope.year}\n\n"
                f"Open {name} at its main menu?\n"
                f"Choose this class inside {name}.\n\n"
                f"O. Confirm and open {name}\n"
                "B. Cancel\nM. Teacher Home\nQ. Quit\nSelection: "
            )
            output.flush()
            confirmed = read_choice()
            if confirmed is None or confirmed == "q":
                return "quit", False, ""
            if confirmed == "m":
                return "home", False, ""
            if confirmed not in {"o", "l"}:
                detail_feedback = "Cancelled. No application launched."
                continue
            if not scope_current(scope):
                output.write(
                    "Classroom context changed. Prior observation discarded.\n"
                )
                return "home", False, ""
            try:
                succeeded = open_owner(scope, item.owner) is True
            except (Exception, KeyboardInterrupt):
                succeeded = False
            feedback = (
                f"Returned from {name}." if succeeded else
                f"{name} did not open or return successfully. No review is confirmed."
            )
            # Return directly to stale results, not an extra menu or refresh.
            return "back", True, feedback
        detail_feedback = "Choose a listed command."


def browse_dashboard(
    session: DashboardSession, *, read_choice: ReadChoice, output: TextIO,
    show_header: ShowHeader, scope_current: Callable[[DashboardScope], bool],
    confirm: Callable[[DashboardScope], str | None], refresh: Refresh,
    open_owner: OpenOwner | None = None,
    notes_hint: Callable[[], str] | None = None,
    notes_choice: NotesChoice | None = None,
    read_raw_choice: ReadChoice | None = None,
) -> Navigation:
    scope = session.observation.scope
    feedback = ""
    while True:
        if not scope_current(scope):
            output.write("Classroom context changed. Prior observation discarded.\n")
            return "home"
        notes = (
            notes_hint() if notes_hint is not None and notes_choice is not None else ""
        )
        width, height = _viewport(output)
        session = _fit_page(session, width, height, notes=notes, feedback=feedback)
        page = dashboard_page(session)
        show_header(heading(session))
        _write_dashboard(
            session, page, output, width=width, notes=notes, feedback=feedback,
        )
        output.write("Selection: ")
        output.flush()
        raw = read_raw_choice() if read_raw_choice is not None else read_choice()
        if raw is None:
            return "quit"
        choice = raw.strip().lower()
        if choice in {"t", ":notes"} and notes_choice is not None:
            if not scope_current(scope):
                output.write(
                    "Classroom context changed. Prior observation discarded.\n"
                )
                return "home"
            destination = notes_choice(raw)
            if destination == "quit":
                return "quit"
            if destination == "home":
                return "home"
            if destination == "back":
                if not scope_current(scope):
                    output.write(
                        "Classroom context changed. Prior observation discarded.\n"
                    )
                    return "home"
                # Core owns Notes durability; keep the exact view, not a
                # replayed evaluation or a Notes-derived attention mutation.
                continue
        if choice == "q":
            return "quit"
        if choice in {"", "m"}:
            return "home"
        if choice in {"b", "s"}:
            return "select"
        if choice == "d":
            destination = _show_details(
                session, read_choice=read_choice, output=output,
                show_header=show_header,
            )
            if destination in {"home", "quit"}:
                return destination
            continue
        if choice in {"n", "p"}:
            target = page.page_index + (1 if choice == "n" else -1)
            if 0 <= target < page.page_count:
                session = move_dashboard_page(session, target)
            else:
                feedback = "No further page in that direction."
        elif choice == "c":
            session = filter_dashboard(session)
        elif choice == "f":
            session, destination = _filter_menu(
                session, read_choice=read_choice, output=output,
                show_header=show_header,
            )
            if destination in {"home", "quit"}:
                return destination
        elif choice == "r":
            confirmed = confirm(scope)
            if confirmed is None or confirmed == "q":
                return "quit"
            if confirmed == "m":
                return "home"
            if confirmed != "e":
                feedback = "Cancelled. No new check was started."
                continue
            session = mark_dashboard_stale(session)
            fresh, scope_refused = refresh(scope)
            if scope_refused:
                output.write(
                    "Classroom context unavailable. Prior observation discarded.\n"
                )
                return "home"
            if fresh is None:
                feedback = "Check failed. No new results are available."
            else:
                session = fresh
                feedback = ""
        elif choice.isdecimal():
            if not scope_current(scope):
                output.write(
                    "Classroom context changed. Prior observation discarded.\n"
                )
                return "home"
            item = resolve_dashboard_item(session, page, int(choice))
            if item is None:
                feedback = "Item unavailable or stale. Check again or choose an item."
                continue
            destination, attempted, message = _item_detail(
                session, item, read_choice=read_choice, output=output,
                show_header=show_header, scope_current=scope_current,
                open_owner=open_owner,
            )
            if attempted:
                session = mark_dashboard_stale(session)
            if message:
                feedback = message
            if destination in {"home", "quit"}:
                return destination
        else:
            feedback = "Choose a listed command."
