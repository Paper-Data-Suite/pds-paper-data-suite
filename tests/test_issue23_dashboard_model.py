"""Pure B1 dashboard contract tests; no real workspace or native owner calls."""

from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import pytest

from paper_data_suite.evergreen_local_registry import APPROVED_COMPONENTS
from paper_data_suite.module_attention_dashboard import (
    DashboardObservation,
    DashboardScope,
    build_dashboard_observation,
    dashboard_categories,
    dashboard_page,
    filter_dashboard,
    mark_dashboard_stale,
    move_dashboard_page,
    resolve_dashboard_item,
    start_dashboard_session,
)
from paper_data_suite.module_attention_label_policy import GENERIC_ATTENTION_LABEL
from paper_data_suite.module_attention_projection import (
    AttentionItem,
    AttentionModuleRow,
    AttentionProjection,
)

_OWNERS = ("scoreform", "quillan", "concord", "meridian", "portia")
_NOW = datetime(2026, 12, 13, tzinfo=timezone.utc)


def _scope(tmp_path: Path) -> DashboardScope:
    return DashboardScope(tmp_path, "2026-2027", "fictional_class", _OWNERS)


def _item(
    owner: str, code: str, count: int | None,
) -> AttentionItem:
    return AttentionItem(owner, count, code, "fictional_class", None, None)


def _projection(count: int = 32) -> AttentionProjection:
    rows = []
    for component in APPROVED_COMPONENTS:
        if not component.launchable:
            continue
        owner = component.component_id
        row = AttentionModuleRow(
            owner, component.display_name, "not_evaluated",
            "declared_unvalidated", "valid",
        )
        if owner == "scoreform":
            row = replace(row, state="evaluated_items", items=tuple(
                _item(owner, f"private_canary_{i:02}", i if i else None)
                for i in range(count)
            ))
        elif owner == "quillan":
            row = replace(
                row, state="evaluated_partial", notice_count=1,
                items=(_item(owner, "quillan_scan_review", 0),),
            )
        elif owner == "concord":
            row = replace(row, state="evaluated_empty")
        elif owner == "meridian":
            row = replace(row, state="evaluated_partial", notice_count=1)
        rows.append(row)
    return AttentionProjection(tuple(rows), "partial", 2, 0, "fictional_class")


_STATES = (
    ("scoreform", "evaluated"),
    ("quillan", "evaluated_partial"),
    ("concord", "evaluated"),
    ("meridian", "evaluated_partial"),
    ("portia", "custody_unqualified"),
)


def _observe(
    tmp_path: Path, projection: AttentionProjection | None = None,
) -> DashboardObservation:
    return build_dashboard_observation(
        scope=_scope(tmp_path),
        projection=projection if projection is not None else _projection(),
        owner_states=_STATES,
        observed_at=_NOW,
    )


def test_all_categories_reachable_with_safe_ordinal(tmp_path: Path) -> None:
    observed = _observe(tmp_path)
    session = filter_dashboard(start_dashboard_session(observed), owner="scoreform")
    seen = []
    for index in range(dashboard_page(session).page_count):
        session = move_dashboard_page(session, index)
        page = dashboard_page(session)
        assert len(page.items) <= 5
        assert page.matching_count == 32
        for position, item in enumerate(page.items, 1):
            assert resolve_dashboard_item(session, page, position) == item
            seen.append(item)
    assert [item.ordinal for item in seen] == list(range(32))
    assert [item.count for item in seen] == [None, *range(1, 32)]
    assert {item.label for item in seen} == {GENERIC_ATTENTION_LABEL}
    assert "private_canary" not in repr(observed)
    assert "fictional_class" not in repr(observed)
    assert str(tmp_path) not in repr(observed)


def test_coverage_and_status_not_filter_dependent(tmp_path: Path) -> None:
    observed = _observe(tmp_path)
    assert (observed.evaluated_count, observed.selected_count) == (2, 5)
    assert (observed.supported_count, observed.overall_count) == (5, 6)
    rows = {row.owner: row for row in observed.rows}
    assert rows["quillan"].state == "evaluated_partial"
    assert rows["quillan"].items[0].count == 0
    assert rows["meridian"].state == "evaluated_partial"
    assert rows["meridian"].items == ()
    assert rows["concord"].state == "evaluated_empty"
    assert rows["portia"].state == "custody_unqualified"
    assert rows["portia"].selected
    assert rows["vitrine"].state == "deferred"
    assert not rows["vitrine"].selected
    session = start_dashboard_session(observed)
    empty = filter_dashboard(session, owner="concord")
    assert dashboard_page(empty).matching_count == 0
    assert empty.observation is observed
    category = rows["quillan"].items[0].label
    assert category in dashboard_categories(session)
    none = filter_dashboard(session, owner="scoreform", category=category)
    assert dashboard_page(none).items == ()
    assert dashboard_page(none).first == dashboard_page(none).last == 0
    partial = filter_dashboard(session, state="evaluated_partial")
    assert dashboard_page(partial).items == rows["quillan"].items
    assert dashboard_page(filter_dashboard(partial)).matching_count == 33


def test_stale_page_and_observation_never_reuse_selection(tmp_path: Path) -> None:
    observation = _observe(tmp_path)
    session = start_dashboard_session(observation)
    page = dashboard_page(session)
    assert resolve_dashboard_item(session, page, 1) is not None
    assert resolve_dashboard_item(session, page, True) is None
    assert resolve_dashboard_item(session, page, 0) is None
    assert resolve_dashboard_item(session, page, 6) is None
    assert resolve_dashboard_item(
        move_dashboard_page(session, 1), page, 1,
    ) is None
    assert resolve_dashboard_item(
        filter_dashboard(session), page, 1,
    ) is None
    assert resolve_dashboard_item(
        start_dashboard_session(_observe(tmp_path)), page, 1,
    ) is None
    stale = mark_dashboard_stale(session)
    assert dashboard_page(stale).items == page.items
    assert resolve_dashboard_item(stale, dashboard_page(stale), 1) is None
    assert resolve_dashboard_item(
        session, replace(page, items=page.items[::-1]), 1,
    ) is None


@pytest.mark.parametrize("index", [-1, 7, True])
def test_invalid_page_rejected(tmp_path: Path, index: int) -> None:
    session = start_dashboard_session(_observe(tmp_path))
    with pytest.raises(ValueError, match="invalid_dashboard_page"):
        move_dashboard_page(session, index)


def test_unknown_filters_rejected(tmp_path: Path) -> None:
    session = start_dashboard_session(_observe(tmp_path))
    for args in (
        {"owner": "private_canary"}, {"category": "private_canary_00"},
        {"state": "fake_clear"},
    ):
        with pytest.raises(ValueError, match="invalid_dashboard_filter"):
            filter_dashboard(session, **args)


def test_over_limit_wrong_class_and_unselected_evidence_refused(
    tmp_path: Path,
) -> None:
    projection = _projection()
    for invalid in (
        _projection(33),
        replace(projection, requested_class_id="foreign"),
    ):
        with pytest.raises(ValueError, match="invalid_dashboard_observation"):
            _observe(tmp_path, invalid)
    with pytest.raises(ValueError, match="invalid_dashboard_observation"):
        build_dashboard_observation(
            scope=replace(_scope(tmp_path), owners=("quillan",)),
            projection=projection,
            owner_states=(("quillan", "evaluated_partial"),),
            observed_at=_NOW,
        )


def test_wrong_outcome_order_and_foreign_owner_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="invalid_dashboard_scope"):
        replace(_scope(tmp_path), owners=("vitrine",))
    with pytest.raises(ValueError, match="invalid_dashboard_observation"):
        build_dashboard_observation(
            scope=_scope(tmp_path), projection=_projection(),
            owner_states=_STATES[::-1], observed_at=_NOW,
        )


def test_projection_disagreement_is_not_clearance(tmp_path: Path) -> None:
    observation = build_dashboard_observation(
        scope=_scope(tmp_path), projection=_projection(),
        owner_states=(
            ("scoreform", "evaluated_partial"), *_STATES[1:],
        ), observed_at=_NOW,
    )
    assert observation.rows[0].state == "result_invalid"
    assert observation.rows[0].items == ()
    assert observation.evaluated_count == 1
    assert observation.rows[1].items


def test_hostile_primitive_subclass_never_reaches_safe_observation(
    tmp_path: Path,
) -> None:
    class PrivateState(str):
        def __repr__(self) -> str:
            return "PRIVATE_CANARY"

    projection = _projection()
    invalid = replace(
        projection, modules=(
            replace(projection.modules[0], state=PrivateState("evaluated_items")),
            *projection.modules[1:],
        ),
    )
    with pytest.raises(ValueError, match="^invalid_dashboard_observation$") as error:
        _observe(tmp_path, invalid)
    assert "PRIVATE_CANARY" not in str(error.value)


def test_scope_changed_observation_is_not_actionable(tmp_path: Path) -> None:
    observation = build_dashboard_observation(
        scope=_scope(tmp_path), projection=_projection(),
        owner_states=(*_STATES[:-1], ("portia", "scope_changed")),
        observed_at=_NOW,
    )
    session = start_dashboard_session(observation)
    assert session.stale
    assert dashboard_page(session).items
    assert resolve_dashboard_item(session, dashboard_page(session), 1) is None
