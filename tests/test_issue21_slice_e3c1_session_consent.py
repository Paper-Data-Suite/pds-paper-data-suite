"""E3C1 selected-scope, short-lived, one-shot consent-intent refusal tests.

All paths and classes are fictional, created under pytest tmp_path. Never
invokes producers, readiness, attention or owner actions; never uses real
classroom records.
"""

from __future__ import annotations

import hashlib
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import pytest
from pds_core.classes import ensure_class_folder
from pds_core.school_years import open_school_year
from pds_core.workspace import ensure_workspace_root

from paper_data_suite import module_attention_selection as selection
from paper_data_suite.module_attention_session_consent import (
    AttentionConsentSession,
    begin_attention_consent,
)

YEAR = "2026-2027"
CLASS = "class_a"
OWNERS = ("scoreform", "quillan", "concord")
CHALLENGE = "a1b2c3d4"
PRIVATE = "PRIVATE_STUDENT_ID_DO_NOT_DISPLAY"


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    workspace = tmp_path / "synthetic_workspace"
    ensure_workspace_root(workspace)
    open_school_year(
        workspace, YEAR, opened_at=datetime(2026, 9, 8, tzinfo=timezone.utc)
    )
    ensure_class_folder(workspace, CLASS)
    (workspace / "private_canary.txt").write_text(PRIVATE, encoding="utf-8")
    monkeypatch.setattr(
        selection, "resolve_workspace_root", lambda: workspace
    )
    return workspace


def _begin(
    root: Path, *, clock_value: list[float] | None = None,
    owners: tuple[str, ...] = OWNERS,
) -> AttentionConsentSession:
    clock_value = clock_value if clock_value is not None else [10.0]
    result = begin_attention_consent(
        workspace_root=root, active_school_year=YEAR,
        class_id=CLASS, requested_owners=owners,
        clock=lambda: clock_value[0],
        code_factory=lambda n: CHALLENGE if n == 4 else "invalid",
    )
    assert isinstance(result, AttentionConsentSession)
    return result


def _consume(
    session: AttentionConsentSession, root: Path,
    *, code: object = CHALLENGE,
    year: str = YEAR, class_id: str = CLASS,
    owners: tuple[str, ...] = OWNERS,
) -> str:
    return session.consume(
        code, current_workspace_root=root,
        current_school_year=year, current_class_id=class_id,
        current_owners=owners,
    ).code


def _snapshot(root: Path) -> tuple[tuple[str, str], ...]:
    rows: list[tuple[str, str]] = []
    for item in root.rglob("*"):
        relative = item.relative_to(root).as_posix()
        if item.is_file():
            rows.append((relative, hashlib.sha256(item.read_bytes()).hexdigest()))
        else:
            rows.append((relative + "/", "directory"))
    return tuple(sorted(rows))


def test_real_b0_preview_and_intent_one_use_no_workspace_writes(
    root: Path,
) -> None:
    before = _snapshot(root)
    session = _begin(root)
    preview = session.preview()
    assert preview.code == "preview_ready"
    assert preview.requested_owners == OWNERS
    assert preview.active_school_year == YEAR
    assert preview.class_id == CLASS
    assert preview.confirmation_code == CHALLENGE
    assert PRIVATE not in repr(preview)
    assert str(root) not in repr(session)
    assert CHALLENGE not in repr(session)
    assert CHALLENGE not in repr(preview)
    assert _consume(session, root) == "intent_confirmed"
    assert session.preview().code == "already_consumed"
    assert _consume(session, root) == "already_consumed"
    assert before == _snapshot(root)


@pytest.mark.parametrize(
    "bad_code",
    ["", "WRONG123", "a1b2c3d!", "a1b2c3d4 ", 0, None, "\u2603" * 8],
)
def test_invalid_code_consumes_challenge_without_callback(
    root: Path, bad_code: object,
) -> None:
    session = _begin(root)
    assert _consume(session, root, code=bad_code) in {
        "confirmation_required", "confirmation_rejected"
    }
    assert _consume(session, root) == "already_consumed"


def test_challenge_expires_and_cannot_be_replayed(root: Path) -> None:
    time_now = [10.0]
    session = _begin(root, clock_value=time_now)
    time_now[0] += 120.0
    assert session.preview().code == "confirmation_expired"
    assert _consume(session, root) == "confirmation_expired"
    assert _consume(session, root) == "already_consumed"


@pytest.mark.parametrize("drift", ["workspace", "year", "class", "owners"])
def test_changed_selection_is_denied_and_consumed(
    root: Path, drift: str,
) -> None:
    session = _begin(root)
    arguments = {
        "root": root,
        "year": YEAR,
        "class_id": CLASS,
        "owners": OWNERS,
    }
    if drift == "workspace":
        arguments["root"] = root.parent / "another_workspace"
    if drift == "year":
        arguments["year"] = "2025-2026"
    if drift == "class":
        arguments["class_id"] = "class_b"
    if drift == "owners":
        arguments["owners"] = ("quillan",)
    result = session.consume(
        CHALLENGE,
        current_workspace_root=arguments["root"],
        current_school_year=arguments["year"],
        current_class_id=arguments["class_id"],
        current_owners=arguments["owners"],
    )
    assert result.code == "scope_changed"
    assert _consume(session, root) == "already_consumed"


def test_current_core_workspace_switch_blocks_replay(
    root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    session = _begin(root)
    monkeypatch.setattr(
        selection, "resolve_workspace_root",
        lambda: root.parent / "unselected",
    )
    assert _consume(session, root) == "scope_changed"
    assert _consume(session, root) == "already_consumed"


def test_class_disappears_after_preview_blocks_confirmation(
    root: Path,
) -> None:
    session = _begin(root)
    # Do not actually modify Core files: fake the post-issuance B0 result.
    from paper_data_suite.module_attention_selection import (
        AttentionScopePreflight,
    )

    session._scope_reader = lambda **_kwargs: AttentionScopePreflight(
        code="class_unavailable"
    )
    assert _consume(session, root) == "scope_changed"


@pytest.mark.parametrize(
    "owners",
    [
        (),
        ("scoreform", "scoreform"),
        ("portia",),
        ("concord", "scoreform"),
    ],
)
def test_invalid_or_reordered_owners_do_not_mint_session(
    root: Path, owners: tuple[str, ...],
) -> None:
    calls: list[str] = []

    def factory(size: int) -> str:
        calls.append("issued")
        return CHALLENGE

    result = begin_attention_consent(
        workspace_root=root, active_school_year=YEAR,
        class_id=CLASS, requested_owners=owners,
        code_factory=factory,
    )
    assert result is None
    if owners == ("concord", "scoreform"):
        # A valid set but the wrong canonical order fails B0; never minted.
        assert calls in ([], ["issued"])
    else:
        assert calls == []


@pytest.mark.parametrize(
    "challenge", ["", "private_token", "Z" * 8, "a1b2c3d", "a1b2c3d44"]
)
def test_code_factory_unexpected_output_refused(
    root: Path, challenge: str,
) -> None:
    session = begin_attention_consent(
        workspace_root=root, active_school_year=YEAR,
        class_id=CLASS, requested_owners=OWNERS,
        code_factory=lambda _: challenge,
    )
    assert session is None


def test_nonfinite_clock_never_creates_usable_challenge(root: Path) -> None:
    for value in (float("nan"), float("inf"), float("-inf")):
        session = begin_attention_consent(
            workspace_root=root, active_school_year=YEAR,
            class_id=CLASS, requested_owners=OWNERS,
            clock=lambda: value,
        )
        assert session is None


def test_concurrent_consumers_only_one_can_succeed(root: Path) -> None:
    session = _begin(root)

    def attempt(_: int) -> str:
        return _consume(session, root)

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(attempt, range(8)))
    assert results.count("intent_confirmed") == 1
    assert results.count("already_consumed") == 7


def test_session_has_no_executable_capability_or_provider_import(
    root: Path,
) -> None:
    import inspect

    from paper_data_suite import module_attention_session_consent as module

    session = _begin(root)
    assert not hasattr(session, "invoke")
    assert not hasattr(session, "attention_provider")
    assert not hasattr(session, "validated_profile")
    body = inspect.getsource(module)
    assert "diagnose_selected_core_provider" not in body
    assert "invoke_module_attention" not in body
    assert "owner_action" not in body
    assert "teacher_home" not in body
