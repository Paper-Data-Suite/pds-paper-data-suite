"""Issue #23 B2: bounded dashboard terminal presentation and navigation.

Only validated minimized observations are rendered. Injected callbacks are
explicit read/confirm boundaries; page and filter operations are pure.
"""

from __future__ import annotations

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
    resolve_dashboard_item,
)

_STATUS = {
    "evaluated_empty": "Evaluated: no items reported",
    "evaluated_items": "Evaluated: attention reported",
    "evaluated_partial": "Incomplete evaluation: attention may remain",
    "not_evaluated": "Attention not evaluated",
    "deferred": "Attention not evaluated — deferred for this class scope",
    "metadata_unqualified": "registration not qualified; status remains unknown",
    "custody_unqualified": "installed release not verified; status remains unknown",
    "diagnosis_unqualified": (
        "provider failed compatibility checks; status remains unknown"
    ),
    "capability_absent": (
        "provider has no attention capability; status remains unknown"
    ),
    "scope_changed": "selected classroom context changed; status remains unknown",
    "provider_failed": "provider failed during evaluation; status remains unknown",
    "result_invalid": "provider returned an invalid result; status remains unknown",
    "evaluation_unavailable": (
        "provider could not evaluate this class; status remains unknown"
    ),
}
Navigation = Literal["home", "quit", "select", "back"]
ReadChoice = Callable[[], str | None]
ShowHeader = Callable[[str], None]
# Scope refusal is distinct from a same-scope evaluation failure.
Refresh = Callable[[DashboardScope], tuple[DashboardSession | None, bool]]
OpenOwner = Callable[[DashboardScope, str], bool]
NotesChoice = Callable[[str], str | None]
_FILTER_PAGE_SIZE = 5


def _count_text(item: DashboardItem) -> str:
    return (
        "count not supplied" if item.count is None else f"owner count: {item.count}"
    )


def _owner_name(session: DashboardSession, owner: str) -> str:
    return next(row.name for row in session.observation.rows if row.owner == owner)


def _write_dashboard(
    session: DashboardSession, page: DashboardPage, output: TextIO,
) -> None:
    observed = session.observation
    scope = observed.scope
    evaluated = observed.evaluated_count
    coverage = "partial" if evaluated else "none_evaluated"
    timestamp = observed.observed_at.strftime("%Y-%m-%d %H:%M:%S UTC")
    output.write(
        "\nATTENTION — read-only module reports; no actions executed\n"
        f"Class: {scope.class_id} ({scope.year})\n"
        f"Observation: {timestamp} (evaluation time, not academic as-of)\n"
        f"Selected coverage: {evaluated}/{observed.selected_count} fully evaluated.\n"
        f"Supported class coverage: {evaluated}/{observed.supported_count}.\n"
        f"Coverage: {evaluated}/{observed.overall_count} modules evaluated "
        f"({coverage}).\n"
        "Not evaluated, unavailable and failed are UNKNOWN, not zero.\n"
        "Counts are owner-supplied and are not added across modules.\n"
    )
    if session.stale:
        output.write("REFRESH REQUIRED: previous observation only; not current.\n")
    for row in observed.rows:
        output.write(f"{row.name}: {_STATUS[row.state]}.\n")
        if row.state == "evaluated_partial":
            output.write("  INCOMPLETE: uninspected sources may contain more work.\n")
            if not row.items:
                output.write(
                    "  No items confirmed in inspected sources; not an all-clear.\n"
                )
        if row.items:
            output.write(f"  {len(row.items)} reported category row(s).\n")
        if row.notice_count:
            output.write(f"  {row.notice_count} owner notice(s); text not shown.\n")
    if evaluated != observed.selected_count:
        output.write(
            "Evaluation was partial. Unavailable modules have not been cleared.\n"
        )
    filters: list[str] = []
    if session.owner_filter is not None:
        filters.append("owner: " + _owner_name(session, session.owner_filter))
    if session.category_filter is not None:
        filters.append("category: " + session.category_filter)
    if session.state_filter is not None:
        filters.append("state: " + _STATUS[session.state_filter])
    output.write("\nFilters: " + ("; ".join(filters) if filters else "none") + "\n")
    output.write(
        f"Page {page.page_index + 1}/{page.page_count} — "
        f"showing {page.first}–{page.last} of {page.matching_count} matching rows.\n"
    )
    if not page.items:
        if any(row.items for row in observed.rows):
            output.write(
                "No items match these filters; source observations unchanged.\n"
            )
        else:
            output.write("No confirmed category rows; see owner states above.\n")
    for position, item in enumerate(page.items, 1):
        output.write(
            f" {position}. {_owner_name(session, item.owner)} — "
            f"{item.label} ({_count_text(item)})\n"
        )
    remaining = page.matching_count - page.last
    if remaining:
        output.write(f" {remaining} additional matching row(s) on later pages.\n")
    output.write(
        "\n1–5: Item detail   N/P: Next/Previous page\n"
        "F: Filter   C: Clear filters   R: Refresh   S: New selection\n"
        "Enter / B / M: Teacher Home   Q: Quit Suite\n"
    )


def _choose_filter_value(
    options: tuple[tuple[str, str], ...], *,
    read_choice: ReadChoice, output: TextIO, show_header: ShowHeader,
) -> tuple[str | None, Navigation]:
    index = 0
    pages = max(1, (len(options) + _FILTER_PAGE_SIZE - 1) // _FILTER_PAGE_SIZE)
    while True:
        show_header("Attention Needed — Filter value")
        start = index * _FILTER_PAGE_SIZE
        visible = options[start:start + _FILTER_PAGE_SIZE]
        output.write(f"Page {index + 1}/{pages}\n 0. Any\n")
        for position, (_, label) in enumerate(visible, 1):
            output.write(f" {position}. {label}\n")
        output.write("N/P: Next/Previous   B: Back   M: Home   Q: Quit\nSelection: ")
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
            else:
                output.write("No further filter choices in that direction.\n")
        elif choice.isdecimal() and 1 <= int(choice) <= len(visible):
            return visible[int(choice) - 1][0], "select"
        else:
            output.write("Choose a listed filter value or navigation command.\n")


def _filter_menu(
    session: DashboardSession, *, read_choice: ReadChoice, output: TextIO,
    show_header: ShowHeader,
) -> tuple[DashboardSession, Navigation]:
    show_header("Attention Needed — Filter")
    output.write(
        "1. Owner\n2. Category\n3. Evaluation state\n"
        "B: Back   M: Home   Q: Quit\nSelection: "
    )
    output.flush()
    choice = read_choice()
    if choice is None or choice == "q":
        return session, "quit"
    if choice == "m":
        return session, "home"
    if choice == "1":
        options = tuple((row.owner, row.name) for row in session.observation.rows)
    elif choice == "2":
        options = tuple((label, label) for label in dashboard_categories(session))
    elif choice == "3":
        options = tuple(dict.fromkeys(
            (row.state, _STATUS[row.state]) for row in session.observation.rows
        ))
    else:
        return session, "back"
    value, destination = _choose_filter_value(
        options, read_choice=read_choice, output=output, show_header=show_header,
    )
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
) -> tuple[Navigation, bool]:
    show_header("Attention Needed — Item detail")
    output.write(
        f"{_owner_name(session, item.owner)}\n"
        f"{item.label} ({_count_text(item)})\n"
        "This is an owner-reported category, not an individual work target.\n"
        "No module action has been executed.\n"
    )
    if item.guidance is None:
        output.write("Review this category in the reporting application.\n")
    else:
        output.write(item.guidance + "\n")
    if open_owner is not None:
        output.write(f"O: Open {_owner_name(session, item.owner)} application\n")
    output.write("Enter / B: Back   M: Home   Q: Quit\nSelection: ")
    output.flush()
    scope = session.observation.scope
    while True:
        choice = read_choice()
        if choice is None or choice == "q":
            return "quit", False
        if choice == "m":
            return "home", False
        if choice in {"", "b"}:
            return "back", False
        if choice == "o" and open_owner is not None:
            if session.stale or not scope_current(scope):
                output.write(
                    "Classroom context changed. Prior observation discarded.\n"
                )
                return "home", False
            show_header("Attention Needed — Confirm application entry")
            output.write(
                f"Open {_owner_name(session, item.owner)} application?\n"
                "This opens the application, not a specific work item.\n"
                "Select the intended class inside that application.\n"
                "The application controls any subsequent changes.\n"
                "L: Launch   Enter/B: Cancel   M: Home   Q: Quit\nConfirmation: "
            )
            output.flush()
            confirmed = read_choice()
            if confirmed is None or confirmed == "q":
                return "quit", False
            if confirmed == "m":
                return "home", False
            if confirmed != "l":
                output.write("Cancelled. No application launched.\n")
                return "back", False
            if not scope_current(scope):
                output.write(
                    "Classroom context changed. Prior observation discarded.\n"
                )
                return "home", False
            try:
                succeeded = open_owner(scope, item.owner) is True
            except (Exception, KeyboardInterrupt):
                succeeded = False
            show_header("Attention Needed — Application return")
            output.write(
                "Application returned. Refresh required before further handoff.\n"
                if succeeded else
                "Application unavailable or unsuccessful. No clearance implied.\n"
            )
            output.write("Enter/B: Dashboard   M: Home   Q: Quit\nSelection: ")
            output.flush()
            # This is a result pause, not an action or Notes prompt.
            while True:
                returned = read_choice()
                if returned is None or returned == "q":
                    return "quit", True
                if returned == "m":
                    return "home", True
                if returned in {"", "b"}:
                    return "back", True
                output.write("Choose Enter, B, M or Q.\nSelection: ")
                output.flush()
        output.write("Choose a listed item-detail command.\nSelection: ")
        output.flush()


def browse_dashboard(
    session: DashboardSession, *, read_choice: ReadChoice, output: TextIO,
    show_header: ShowHeader, scope_current: Callable[[DashboardScope], bool],
    confirm: Callable[[DashboardScope], str | None], refresh: Refresh,
    open_owner: OpenOwner | None = None,
    notes_hint: Callable[[], None] | None = None,
    notes_choice: NotesChoice | None = None,
    read_raw_choice: ReadChoice | None = None,
) -> Navigation:
    scope = session.observation.scope
    while True:
        if not scope_current(scope):
            output.write("Classroom context changed. Prior observation discarded.\n")
            return "home"
        show_header("Attention Needed — Results")
        page = dashboard_page(session)
        _write_dashboard(session, page, output)
        # Only this explicitly advertised overview menu admits Notes.
        # Filter/detail, consent and result-pause readers are unchanged.
        if notes_hint is not None and notes_choice is not None:
            notes_hint()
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
        if choice in {"", "b", "m"}:
            return "home"
        if choice == "s":
            return "select"
        if choice in {"n", "p"}:
            target = page.page_index + (1 if choice == "n" else -1)
            if 0 <= target < page.page_count:
                session = move_dashboard_page(session, target)
            else:
                output.write("No further results page in that direction.\n")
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
                output.write("Cancelled. No attention evaluation started.\n")
                continue
            session = mark_dashboard_stale(session)
            fresh, scope_refused = refresh(scope)
            if scope_refused:
                output.write(
                    "Classroom context unavailable. Prior observation discarded.\n"
                )
                return "home"
            if fresh is None:
                output.write("Refresh failed. Previous observation is not current.\n")
            else:
                session = fresh
        elif choice.isdecimal():
            if not scope_current(scope):
                output.write(
                    "Classroom context changed. Prior observation discarded.\n"
                )
                return "home"
            item = resolve_dashboard_item(session, page, int(choice))
            if item is None:
                output.write(
                    "Item unavailable or stale; refresh or choose a visible row.\n"
                )
                continue
            destination, attempted = _item_detail(
                session, item, read_choice=read_choice, output=output,
                show_header=show_header, scope_current=scope_current,
                open_owner=open_owner,
            )
            if attempted:
                session = mark_dashboard_stale(session)
            if destination in {"home", "quit"}:
                return destination
        else:
            output.write("Choose a listed dashboard command.\n")
