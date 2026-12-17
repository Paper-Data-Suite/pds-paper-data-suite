"""Issue #23 B1: bounded, ephemeral, privacy-minimized dashboard model.

Pure projection and browsing only. No provider calls, filesystem reads,
launches, Notes writes or durable state. A page selection is not authority
to execute anything; the UI must revalidate scope and launcher at action time.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path

from paper_data_suite.evergreen_local_registry import APPROVED_COMPONENTS
from paper_data_suite.module_attention_guidance import (
    allowed_manual_guidance,
    reviewed_manual_guidance,
)
from paper_data_suite.module_attention_label_policy import (
    allowed_attention_label,
    label_for_attention_category,
)
from paper_data_suite.module_attention_owner_policy import CLASS_ATTENTION_OWNERS
from paper_data_suite.module_attention_projection import (
    AttentionItem,
    AttentionModuleRow,
    AttentionProjection,
)
from paper_data_suite.module_attention_rendering import _validate_projection

_OWNER_NAMES = {
    component.component_id: component.display_name
    for component in APPROVED_COMPONENTS if component.launchable
}
_OWNER_ORDER = tuple(_OWNER_NAMES)
_FULL = frozenset({"evaluated_empty", "evaluated_items"})
_FAILURES = frozenset({
    "metadata_unqualified", "custody_unqualified", "diagnosis_unqualified",
    "capability_absent", "scope_changed", "provider_failed", "result_invalid",
    "evaluation_unavailable",
})
_OUTCOMES = _FAILURES | {"evaluated", "evaluated_partial"}
_STATES = _FAILURES | _FULL | {"evaluated_partial", "not_evaluated", "deferred"}
PAGE_SIZE = 5


@dataclass(frozen=True, slots=True)
class DashboardScope:
    """Inert exact context; no path resolution or fallback in this model."""

    root: Path = field(repr=False)
    year: str
    class_id: str = field(repr=False)
    owners: tuple[str, ...]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.root, Path)
            or not self.root.is_absolute()
            or self.root == Path(self.root.anchor)
            or ".." in self.root.parts
            or type(self.year) is not str
            or re.fullmatch(r"[0-9]{4}-[0-9]{4}", self.year) is None
            or type(self.class_id) is not str
            or re.fullmatch(r"[A-Za-z0-9_-]{1,64}", self.class_id) is None
            or type(self.owners) is not tuple
            or not self.owners
            or any(type(owner) is not str for owner in self.owners)
            or self.owners != tuple(
                owner for owner in CLASS_ATTENTION_OWNERS if owner in self.owners
            )
        ):
            raise ValueError("invalid_dashboard_scope")


@dataclass(frozen=True, slots=True)
class DashboardItem:
    """One reviewed display row; no raw provider code, action or work ref."""

    owner: str
    ordinal: int
    label: str
    count: int | None
    guidance: str | None = None


@dataclass(frozen=True, slots=True)
class DashboardOwnerRow:
    owner: str
    name: str
    selected: bool
    state: str
    items: tuple[DashboardItem, ...]
    notice_count: int


@dataclass(frozen=True, slots=True)
class DashboardObservation:
    """Create through build_dashboard_observation, not from provider payloads."""

    scope: DashboardScope = field(repr=False)
    observed_at: datetime
    rows: tuple[DashboardOwnerRow, ...]

    @property
    def evaluated_count(self) -> int:
        return sum(row.selected and row.state in _FULL for row in self.rows)

    @property
    def selected_count(self) -> int:
        return len(self.scope.owners)

    @property
    def supported_count(self) -> int:
        return len(CLASS_ATTENTION_OWNERS)

    @property
    def overall_count(self) -> int:
        return len(_OWNER_ORDER)

    @property
    def scope_changed(self) -> bool:
        return any(row.state == "scope_changed" for row in self.rows)


def build_dashboard_observation(
    *,
    scope: DashboardScope,
    projection: AttentionProjection,
    owner_states: tuple[tuple[str, str], ...],
    observed_at: datetime,
) -> DashboardObservation:
    """Revalidate the projection; keep only reviewed labels and safe counts.

    Selected-owner outcomes, not renderer filter flags, determine admission.
    A failed selected owner is not an unselected owner. A contradictory
    evaluated outcome fails closed for that owner, preserving valid siblings.
    """
    try:
        if (
            type(scope) is not DashboardScope
            or type(projection) is not AttentionProjection
            or type(observed_at) is not datetime
            or observed_at.tzinfo is not timezone.utc
            or type(owner_states) is not tuple
            or len(owner_states) != len(scope.owners)
        ):
            raise ValueError("invalid_dashboard_observation")
        _validate_projection(projection)
        if projection.requested_class_id != scope.class_id:
            raise ValueError("invalid_dashboard_observation")
        states: dict[str, str] = {}
        for owner, pair in zip(scope.owners, owner_states, strict=True):
            if (
                type(pair) is not tuple
                or len(pair) != 2
                or type(pair[0]) is not str
                or pair[0] != owner
                or type(pair[1]) is not str
                or pair[1] not in _OUTCOMES
            ):
                raise ValueError("invalid_dashboard_observation")
            states[owner] = pair[1]
        rows: list[DashboardOwnerRow] = []
        for owner, row in zip(_OWNER_ORDER, projection.modules, strict=True):
            # Reuse only the canonical owner and genuine primitive values.
            # A hostile str subclass must not survive into a safe repr.
            if (
                type(row) is not AttentionModuleRow
                or type(row.module_id) is not str
                or type(row.state) is not str
                or any(type(item) is not AttentionItem for item in row.items)
            ):
                raise ValueError("invalid_dashboard_observation")
            selected = owner in states
            items: tuple[DashboardItem, ...] = ()
            notices = 0
            if not selected:
                # An unrequested owner cannot acquire dashboard evidence.
                if (
                    row.items or row.notice_count
                    or row.state in _FULL | {"evaluated_partial"}
                ):
                    raise ValueError("invalid_dashboard_observation")
                state = "deferred" if owner == "vitrine" else "not_evaluated"
            else:
                outcome = states[owner]
                if (
                    (
                        outcome == "evaluated" and row.state in _FULL
                        and row.notice_count == 0
                    )
                    or (
                        outcome == "evaluated_partial"
                        and row.state == "evaluated_partial"
                    )
                ):
                    state = row.state
                    notices = row.notice_count
                    ordered = sorted(
                        enumerate(row.items),
                        key=lambda pair: (
                            pair[1].class_id or "", pair[1].code, pair[0],
                        ),
                    )
                    items = tuple(
                        DashboardItem(
                            owner, index,
                            label_for_attention_category(owner, item.code),
                            item.count,
                            reviewed_manual_guidance(owner, item.code, item.action),
                        )
                        for index, item in ordered
                    )
                else:
                    state = outcome if outcome in _FAILURES else "result_invalid"
            rows.append(DashboardOwnerRow(
                owner, _OWNER_NAMES[owner], selected, state, items, notices,
            ))
        return DashboardObservation(scope, observed_at, tuple(rows))
    except Exception:
        raise ValueError("invalid_dashboard_observation") from None


@dataclass(frozen=True, slots=True)
class DashboardSession:
    """Immutable view state; use the transition helpers to change it."""

    observation: DashboardObservation = field(repr=False)
    owner_filter: str | None = None
    category_filter: str | None = None
    state_filter: str | None = None
    page_index: int = 0
    stale: bool = False
    page_size: int = PAGE_SIZE
    _token: object = field(default_factory=object, repr=False, compare=False)


@dataclass(frozen=True, slots=True)
class DashboardPage:
    items: tuple[DashboardItem, ...]
    matching_count: int
    page_index: int
    page_count: int
    first: int
    last: int
    _token: object = field(repr=False)


def validate_dashboard_observation(observation: DashboardObservation) -> None:
    """Validate the minimized boundary again before terminal presentation."""
    try:
        if (
            type(observation) is not DashboardObservation
            or type(observation.scope) is not DashboardScope
            or type(observation.observed_at) is not datetime
            or observation.observed_at.tzinfo is not timezone.utc
            or type(observation.rows) is not tuple
            or len(observation.rows) != len(_OWNER_ORDER)
        ):
            raise ValueError("invalid_dashboard_observation")
        scope = observation.scope
        DashboardScope(scope.root, scope.year, scope.class_id, scope.owners)
        for owner, row in zip(_OWNER_ORDER, observation.rows, strict=True):
            selected = owner in scope.owners
            if (
                type(row) is not DashboardOwnerRow
                or type(row.owner) is not str
                or row.owner != owner
                or type(row.name) is not str
                or row.name != _OWNER_NAMES[owner]
                or type(row.selected) is not bool
                or row.selected != selected
                or type(row.state) is not str
                or row.state not in _STATES
                or type(row.items) is not tuple
                or len(row.items) > 32
                or type(row.notice_count) is not int
                or not 0 <= row.notice_count <= 16
            ):
                raise ValueError("invalid_dashboard_observation")
            if not selected:
                expected = "deferred" if owner == "vitrine" else "not_evaluated"
                if row.state != expected:
                    raise ValueError("invalid_dashboard_observation")
            elif row.state in {"deferred", "not_evaluated"}:
                raise ValueError("invalid_dashboard_observation")
            if (
                (row.state == "evaluated_items" and not row.items)
                or (row.state == "evaluated_partial" and row.notice_count == 0)
                or (row.state != "evaluated_partial" and row.notice_count != 0)
                or (
                    row.state not in {"evaluated_items", "evaluated_partial"}
                    and row.items
                )
            ):
                raise ValueError("invalid_dashboard_observation")
            ordinals: set[int] = set()
            for item in row.items:
                if (
                    type(item) is not DashboardItem
                    or type(item.owner) is not str
                    or item.owner != owner
                    or type(item.ordinal) is not int
                    or not 0 <= item.ordinal < len(row.items)
                    or item.ordinal in ordinals
                    or not allowed_attention_label(owner, item.label)
                    or not allowed_manual_guidance(owner, item.label, item.guidance)
                    or (
                        item.count is not None
                        and (
                            type(item.count) is not int
                            or not 0 <= item.count <= 1_000_000
                        )
                    )
                ):
                    raise ValueError("invalid_dashboard_observation")
                ordinals.add(item.ordinal)
    except Exception:
        raise ValueError("invalid_dashboard_observation") from None


def start_dashboard_session(observation: DashboardObservation) -> DashboardSession:
    validate_dashboard_observation(observation)
    return DashboardSession(observation, stale=observation.scope_changed)


def _matching(session: DashboardSession) -> tuple[DashboardItem, ...]:
    return tuple(
        item
        for row in session.observation.rows
        if (session.owner_filter is None or row.owner == session.owner_filter)
        and (session.state_filter is None or row.state == session.state_filter)
        for item in row.items
        if session.category_filter is None or item.label == session.category_filter
    )


def dashboard_page(session: DashboardSession) -> DashboardPage:
    """At most PAGE_SIZE items, stable ordering, no hidden terminal tail."""
    matched = _matching(session)
    size = session.page_size
    if type(size) is not int or not 1 <= size <= PAGE_SIZE:
        raise ValueError("invalid_dashboard_page_size")
    page_count = max(1, (len(matched) + size - 1) // size)
    if type(session.page_index) is not int or not 0 <= session.page_index < page_count:
        raise ValueError("invalid_dashboard_page")
    start = session.page_index * size
    items = matched[start:start + size]
    return DashboardPage(
        items, len(matched), session.page_index, page_count,
        start + 1 if items else 0, start + len(items), session._token,
    )


def dashboard_categories(session: DashboardSession) -> tuple[str, ...]:
    """Only observed reviewed labels (including generic), never raw codes."""
    return tuple(dict.fromkeys(
        item.label for row in session.observation.rows for item in row.items
    ))


def filter_dashboard(
    session: DashboardSession,
    *,
    owner: str | None = None,
    category: str | None = None,
    state: str | None = None,
) -> DashboardSession:
    """Replace filters; reset page and selection token, no reevaluation."""
    if (
        (owner is not None and (type(owner) is not str or owner not in _OWNER_NAMES))
        or (
            category is not None
            and (
                type(category) is not str
                or category not in dashboard_categories(session)
            )
        )
        or (state is not None and (type(state) is not str or state not in _STATES))
    ):
        raise ValueError("invalid_dashboard_filter")
    return replace(
        session, owner_filter=owner, category_filter=category,
        state_filter=state, page_index=0, _token=object(),
    )


def move_dashboard_page(session: DashboardSession, page_index: int) -> DashboardSession:
    """Reject invalid indexes instead of clamping to an unintended item."""
    if (
        type(page_index) is not int
        or not 0 <= page_index < dashboard_page(session).page_count
    ):
        raise ValueError("invalid_dashboard_page")
    return replace(session, page_index=page_index, _token=object())


def resize_dashboard_page(session: DashboardSession, size: int) -> DashboardSession:
    """Change only the view; preserve the old first item's vicinity."""
    if type(size) is not int or not 1 <= size <= PAGE_SIZE:
        raise ValueError("invalid_dashboard_page_size")
    if size == session.page_size:
        return session
    first = dashboard_page(session).first
    return replace(
        session, page_size=size, page_index=max(0, first - 1) // size,
        _token=object(),
    )


def mark_dashboard_stale(session: DashboardSession) -> DashboardSession:
    """Keep old information inspectable, but invalidate all selections."""
    return replace(session, stale=True, _token=object())


def resolve_dashboard_item(
    session: DashboardSession, page: DashboardPage, position: int,
) -> DashboardItem | None:
    """One-based visible selection, never a launch authorization."""
    if (
        session.stale
        or type(page) is not DashboardPage
        or page._token is not session._token
        or page != dashboard_page(session)
        or type(position) is not int
        or not 1 <= position <= len(page.items)
    ):
        return None
    return page.items[position - 1]
