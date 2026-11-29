"""Suite #21 E3C1: one-use selected-scope teacher consent intent.

A visible, bounded confirmation phrase is issued only after current Core B0
scope preflight. A response is one-shot, time-limited and revalidates the
current selection. This records explicit intent, NOT authenticated identity,
a reusable execution capability, or approval to access a real workspace.

This module NEVER loads or invokes providers. Teacher Home remains unwired.
"""

from __future__ import annotations

import math
import secrets
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, Literal

from paper_data_suite.module_attention_selection import (
    AttentionScopePreflight,
    prepare_selected_attention_scope,
)

_ALLOWED: Final = ("scoreform", "quillan", "concord")
_MAX_AGE_SECONDS: Final = 120
_CHALLENGE_BYTES: Final = 4

ConsentCode = Literal[
    "preview_ready", "scope_refused", "confirmation_required",
    "confirmation_rejected", "confirmation_expired", "scope_changed",
    "already_consumed", "intent_confirmed",
]
ScopeReader = Callable[..., AttentionScopePreflight]
Clock = Callable[[], float]
CodeFactory = Callable[[int], str]


@dataclass(frozen=True, slots=True)
class ConsentPreview:
    """Teacher-visible prompt only; never includes a workspace path."""

    code: ConsentCode
    requested_owners: tuple[str, ...] = ()
    active_school_year: str | None = field(default=None, repr=False)
    class_id: str | None = field(default=None, repr=False)
    confirmation_code: str | None = field(default=None, repr=False)


@dataclass(frozen=True, slots=True)
class ConsentObservation:
    """One bounded status, with no executable token or private selections."""

    code: ConsentCode

    @property
    def intent_confirmed(self) -> bool:
        return self.code == "intent_confirmed"


class AttentionConsentSession:
    """One-use, scope-bound confirmation; not an authentication primitive."""

    __slots__ = (
        "_root", "_year", "_class", "_owners", "_code", "_expires",
        "_clock", "_scope_reader", "_lock", "_consumed",
    )

    def __init__(
        self,
        *,
        workspace_root: Path,
        active_school_year: str,
        class_id: str,
        requested_owners: tuple[str, ...],
        challenge: str,
        expires_at: float,
        clock: Clock,
        scope_reader: ScopeReader,
    ) -> None:
        self._root = workspace_root
        self._year = active_school_year
        self._class = class_id
        self._owners = requested_owners
        self._code = challenge
        self._expires = expires_at
        self._clock = clock
        self._scope_reader = scope_reader
        self._lock = threading.Lock()
        self._consumed = False

    def __repr__(self) -> str:
        return "AttentionConsentSession(scope_redacted=True)"

    def preview(self) -> ConsentPreview:
        """For a trusted interactive view; do not log or persist the phrase."""
        with self._lock:
            if self._consumed:
                return ConsentPreview("already_consumed")
            try:
                now = self._clock()
                if not math.isfinite(now) or now >= self._expires:
                    return ConsentPreview("confirmation_expired")
            except Exception:
                return ConsentPreview("confirmation_expired")
            return ConsentPreview(
                code="preview_ready",
                requested_owners=self._owners,
                active_school_year=self._year,
                class_id=self._class,
                confirmation_code=self._code,
            )

    def consume(
        self,
        entered_code: object,
        *,
        current_workspace_root: Path,
        current_school_year: str,
        current_class_id: str,
        current_owners: tuple[str, ...],
    ) -> ConsentObservation:
        """Any attempt consumes the one-shot challenge before external reads."""
        with self._lock:
            if self._consumed:
                return ConsentObservation("already_consumed")
            self._consumed = True
            try:
                now = self._clock()
                if not math.isfinite(now) or now >= self._expires:
                    return ConsentObservation("confirmation_expired")
            except Exception:
                return ConsentObservation("confirmation_expired")

            if type(entered_code) is not str or len(entered_code) != len(
                self._code
            ):
                return ConsentObservation("confirmation_required")
            if not entered_code.isascii() or not secrets.compare_digest(
                entered_code, self._code
            ):
                return ConsentObservation("confirmation_rejected")

            if (
                not isinstance(current_workspace_root, Path)
                or current_workspace_root != self._root
                or type(current_school_year) is not str
                or current_school_year != self._year
                or type(current_class_id) is not str
                or current_class_id != self._class
                or type(current_owners) is not tuple
                or current_owners != self._owners
            ):
                return ConsentObservation("scope_changed")

            try:
                current = self._scope_reader(
                    workspace_root=current_workspace_root,
                    active_school_year=current_school_year,
                    class_id=current_class_id,
                    requested_owners=current_owners,
                )
                if (
                    not isinstance(current, AttentionScopePreflight)
                    or current.code != "scope_validated"
                    or current.request is None
                    or current.request.workspace_root != self._root
                    or current.request.active_school_year != self._year
                    or current.request.class_id != self._class
                    or current.requested_owners != self._owners
                ):
                    return ConsentObservation("scope_changed")
            except Exception:
                return ConsentObservation("scope_changed")
            return ConsentObservation("intent_confirmed")


def begin_attention_consent(
    *,
    workspace_root: Path,
    active_school_year: str,
    class_id: str,
    requested_owners: tuple[str, ...],
    clock: Clock = time.monotonic,
    code_factory: CodeFactory = secrets.token_hex,
    scope_reader: ScopeReader = prepare_selected_attention_scope,
) -> AttentionConsentSession | None:
    """Read-only B0 preflight; refuse rather than mint on invalid selection."""
    if (
        not isinstance(workspace_root, Path)
        or type(active_school_year) is not str
        or type(class_id) is not str
        or not class_id
        or type(requested_owners) is not tuple
        or not 1 <= len(requested_owners) <= len(_ALLOWED)
        or len(set(requested_owners)) != len(requested_owners)
        or any(
            type(owner) is not str or owner not in _ALLOWED
            for owner in requested_owners
        )
    ):
        return None

    # Exact caller order matters; reordered owners are a new user selection.
    try:
        starting = scope_reader(
            workspace_root=workspace_root,
            active_school_year=active_school_year,
            class_id=class_id,
            requested_owners=requested_owners,
        )
        now = clock()
        challenge = code_factory(_CHALLENGE_BYTES)
        if (
            not isinstance(starting, AttentionScopePreflight)
            or not starting.scope_validated
            or starting.request is None
            or starting.request.workspace_root != workspace_root
            or starting.request.active_school_year != active_school_year
            or starting.request.class_id != class_id
            or starting.requested_owners != requested_owners
            or type(now) not in (float, int)
            or not math.isfinite(now)
            or type(challenge) is not str
            or len(challenge) != _CHALLENGE_BYTES * 2
            or any(char not in "0123456789abcdef" for char in challenge)
        ):
            return None
    except Exception:
        return None

    return AttentionConsentSession(
        workspace_root=workspace_root,
        active_school_year=active_school_year,
        class_id=class_id,
        requested_owners=requested_owners,
        challenge=challenge,
        expires_at=float(now) + _MAX_AGE_SECONDS,
        clock=clock,
        scope_reader=scope_reader,
    )
