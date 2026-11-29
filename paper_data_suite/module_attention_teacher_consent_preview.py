"""E3C1 explicit teacher confirmation preview, no provider execution.

Only callable on deliberate navigation by a future approved caller. This
preview is intentionally NOT registered in Teacher Home or Suite startup.
A code match records one-use intent and immediately discards it; it does not
launch attention, authenticate a teacher, or retain a reusable grant.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TextIO

from paper_data_suite.module_attention_session_consent import (
    AttentionConsentSession,
    ConsentObservation,
    begin_attention_consent,
)

_MAX_RESPONSE = 32
_DISPLAY_NAMES = {
    "scoreform": "ScoreForm",
    "quillan": "Quillan",
    "concord": "Concord",
}


def run_readonly_attention_consent_preview(
    *,
    input_stream: TextIO,
    output: TextIO,
    workspace_root: Path,
    active_school_year: str,
    class_id: str,
    requested_owners: tuple[str, ...],
    build_session: Callable[..., AttentionConsentSession | None] = (
        begin_attention_consent
    ),
) -> ConsentObservation:
    """Read current Core scope and ONE bounded confirmation response.

    Only a deliberate call to this function can show the preview. Even a
    confirmed code NEVER starts Core/producer evaluation, now or later.
    """
    try:
        session = build_session(
            workspace_root=workspace_root,
            active_school_year=active_school_year,
            class_id=class_id,
            requested_owners=requested_owners,
        )
        if session is None:
            output.write(
                "Attention scope unavailable; no evaluation requested.\n"
            )
            return ConsentObservation("scope_refused")

        preview = session.preview()
        if preview.code != "preview_ready":
            output.write(
                "Attention confirmation unavailable; no evaluation requested.\n"
            )
            return ConsentObservation("confirmation_expired")

        # Only B0-vetted school year, class ID, owner IDs appear. Never show
        # local workspace paths, raw source categories or any student labels.
        if (
            preview.active_school_year != active_school_year
            or preview.class_id != class_id
            or preview.requested_owners != requested_owners
            or preview.confirmation_code is None
            or not all(owner in _DISPLAY_NAMES for owner in requested_owners)
        ):
            return ConsentObservation("scope_refused")

        output.write(
            "\nAttention Evaluation — Consent Preview ONLY\n"
            "This preview does not open or process classroom records.\n"
            "No provider will run even if you confirm.\n"
            f"School year: {active_school_year}\n"
            f"Class: {class_id}\n"
            "Selected modules: "
            + ", ".join(_DISPLAY_NAMES[item] for item in requested_owners)
            + "\n"
            f"Type {preview.confirmation_code} to acknowledge this scope.\n"
            "Press Enter to cancel.\n"
            "Confirmation: "
        )
        output.flush()
        try:
            entered = input_stream.readline(_MAX_RESPONSE + 2)
        except (OSError, EOFError, KeyboardInterrupt, UnicodeError):
            entered = ""
        if (
            not entered
            or len(entered) > _MAX_RESPONSE + 1
            or (len(entered) > _MAX_RESPONSE and not entered.endswith("\n"))
        ):
            entered = ""
        outcome = session.consume(
            entered.rstrip("\r\n"),
            current_workspace_root=workspace_root,
            current_school_year=active_school_year,
            current_class_id=class_id,
            current_owners=requested_owners,
        )
    except Exception:
        output.write(
            "\nConsent preview was unavailable; no evaluation started.\n"
        )
        return ConsentObservation("scope_refused")
    if outcome.intent_confirmed:
        output.write(
            "\nIntent acknowledged for this preview; "
            "no attention evaluation was started.\n"
        )
    else:
        output.write(
            "\nNo consent was recorded; no evaluation was started.\n"
        )
    return outcome
