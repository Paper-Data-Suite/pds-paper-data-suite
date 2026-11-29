"""E3C1 interactive consent preview is explicitly nonexecuting."""

from __future__ import annotations

import io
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
from paper_data_suite.module_attention_teacher_consent_preview import (
    run_readonly_attention_consent_preview,
)

YEAR = "2026-2027"
CLASS = "class_a"
OWNERS = ("scoreform", "quillan", "concord")
CHALLENGE = "abc123ef"
PRIVATE = "PRIVATE_STUDENT_NAME_NEVER_PRINT"


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    folder = tmp_path / PRIVATE
    ensure_workspace_root(folder)
    open_school_year(
        folder, YEAR, opened_at=datetime(2026, 9, 8, tzinfo=timezone.utc)
    )
    ensure_class_folder(folder, CLASS)
    monkeypatch.setattr(
        selection, "resolve_workspace_root", lambda: folder
    )
    return folder


def _builder(
    *,
    workspace_root: Path,
    active_school_year: str,
    class_id: str,
    requested_owners: tuple[str, ...],
) -> AttentionConsentSession | None:
    return begin_attention_consent(
        workspace_root=workspace_root,
        active_school_year=active_school_year,
        class_id=class_id,
        requested_owners=requested_owners,
        clock=lambda: 10.0,
        code_factory=lambda n: CHALLENGE if n == 4 else "",
    )


def _preview(root: Path, response: str) -> tuple[str, str]:
    output = io.StringIO()
    result = run_readonly_attention_consent_preview(
        input_stream=io.StringIO(response),
        output=output, workspace_root=root,
        active_school_year=YEAR, class_id=CLASS,
        requested_owners=OWNERS, build_session=_builder,
    )
    return result.code, output.getvalue()


def test_correct_one_use_preview_collects_intent_but_does_not_evaluate(
    root: Path,
) -> None:
    status, output = _preview(root, CHALLENGE + "\n")
    assert status == "intent_confirmed"
    assert "Consent Preview ONLY" in output
    assert "School year: " + YEAR in output
    assert "Class: " + CLASS in output
    assert "ScoreForm, Quillan, Concord" in output
    assert CHALLENGE in output
    assert "no attention evaluation was started" in output
    assert PRIVATE not in output
    assert str(root) not in output


@pytest.mark.parametrize(
    "response",
    ["", "\n", "WRONG123\n", "abc123ef \n", "evil_private_payload" * 10],
)
def test_wrong_cancelled_or_unbounded_preview_never_grants(
    root: Path, response: str,
) -> None:
    status, output = _preview(root, response)
    assert status != "intent_confirmed"
    assert "No consent was recorded" in output
    assert response.rstrip("\n") not in output or not response.strip()


def test_preview_refuses_foreign_current_workspace_without_prompt(
    root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        selection, "resolve_workspace_root",
        lambda: root.parent / "some_other_workspace",
    )
    status, output = _preview(root, CHALLENGE + "\n")
    assert status == "scope_refused"
    assert CHALLENGE not in output
    assert "no evaluation requested" in output


def test_preview_rejects_nonselected_owner_without_challenge(root: Path) -> None:
    output = io.StringIO()
    result = run_readonly_attention_consent_preview(
        input_stream=io.StringIO(CHALLENGE + "\n"),
        output=output, workspace_root=root,
        active_school_year=YEAR, class_id=CLASS,
        requested_owners=("portia",), build_session=_builder,
    )
    assert result.code == "scope_refused"
    assert CHALLENGE not in output.getvalue()


def test_no_provider_load_even_when_confirmation_matches(root: Path) -> None:
    import inspect

    from paper_data_suite import module_attention_teacher_consent_preview as ui

    source = inspect.getsource(ui)
    assert "invoke_module_attention" not in source
    assert "diagnose_selected_core_provider" not in source
    assert "teacher_home" not in source
    assert _preview(root, CHALLENGE + "\n")[0] == "intent_confirmed"
