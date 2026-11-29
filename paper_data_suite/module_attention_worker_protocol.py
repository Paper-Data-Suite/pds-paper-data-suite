"""Suite #21 E3C2A: bounded synthetic-only worker wire contract.

This is a source-view protocol prototype, NOT a live data authorization or
OS-enforced sandbox. No workspace path, arbitrary filename, student text,
teacher identity, provider action, or producer code is in the wire format.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Final, Literal

_VERSION: Final = "pds21.synthetic-view.v1"
_OWNERS: Final = ("scoreform", "quillan", "concord")
_ITEMS: Final = ("fictional_pending", "fictional_complete", "fictional_unknown")
_MAX_ITEMS: Final = 16
_MAX_BYTES: Final = 2048

WorkerCode = Literal[
    "synthetic_evaluated", "synthetic_incomplete", "invalid_request",
    "invalid_receipt", "worker_failed", "worker_timed_out",
    "live_confinement_unqualified",
]


@dataclass(frozen=True, slots=True)
class SyntheticView:
    """Fixed, fictional classifications; no path or free text."""

    owner: str
    items: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class WorkerObservation:
    """Status codes only. Counts are not real classroom observations."""

    code: WorkerCode
    owner: str | None = None
    pending: int | None = None
    complete: int | None = None


def _no_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
    found: dict[str, object] = {}
    for key, value in pairs:
        if key in found:
            raise ValueError("duplicate JSON key")
        found[key] = value
    return found


def _decode_json(raw: bytes) -> object:
    if type(raw) is not bytes or not 0 < len(raw) <= _MAX_BYTES:
        raise ValueError("invalid frame length")
    try:
        return json.loads(
            raw.decode("utf-8", errors="strict"),
            object_pairs_hook=_no_duplicates,
            parse_constant=lambda _: (_ for _ in ()).throw(
                ValueError("nonfinite JSON number")
            ),
        )
    except (UnicodeError, json.JSONDecodeError, RecursionError) as error:
        raise ValueError("invalid JSON frame") from error


def _valid_view(view: object) -> bool:
    return (
        isinstance(view, SyntheticView)
        and type(view.owner) is str
        and view.owner in _OWNERS
        and type(view.items) is tuple
        and 1 <= len(view.items) <= _MAX_ITEMS
        and all(type(item) is str and item in _ITEMS for item in view.items)
    )


def encode_synthetic_view(view: SyntheticView) -> bytes | None:
    """Produce canonical bytes only for fixed fictional in-memory items."""
    if not _valid_view(view):
        return None
    envelope = {
        "schema": _VERSION,
        "kind": "synthetic_only",
        "owner": view.owner,
        "items": list(view.items),
    }
    encoded = json.dumps(
        envelope, separators=(",", ":"), ensure_ascii=True, sort_keys=True
    ).encode("ascii")
    return encoded if len(encoded) <= _MAX_BYTES else None


def decode_synthetic_view(raw: bytes) -> SyntheticView | None:
    """No external filename, alternate record source or free text allowed."""
    try:
        parsed = _decode_json(raw)
        if (
            type(parsed) is not dict
            or set(parsed) != {"schema", "kind", "owner", "items"}
            or parsed["schema"] != _VERSION
            or parsed["kind"] != "synthetic_only"
            or type(parsed["items"]) is not list
        ):
            return None
        view = SyntheticView(
            owner=parsed["owner"],
            items=tuple(parsed["items"]),
        )
        return view if _valid_view(view) else None
    except (TypeError, ValueError, KeyError):
        return None


def _response_frame(view: SyntheticView) -> bytes:
    """Only bounded fictional statuses, never a provider report."""
    pending = view.items.count("fictional_pending")
    complete = view.items.count("fictional_complete")
    incomplete = "fictional_unknown" in view.items
    return json.dumps(
        {
            "schema": _VERSION,
            "kind": "synthetic_only",
            "owner": view.owner,
            "status": "incomplete" if incomplete else "evaluated",
            "pending": pending if not incomplete else None,
            "complete": complete if not incomplete else None,
        },
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


def respond_to_synthetic_view(raw: bytes) -> bytes | None:
    """Pure synthetic classification; no file or provider IO."""
    view = decode_synthetic_view(raw)
    return _response_frame(view) if view is not None else None


def decode_worker_response(
    raw: bytes, *, expected_owner: str, expected_items: tuple[str, ...]
) -> WorkerObservation:
    """Disallow fake success, owner substitution or partial all-clear."""
    if (
        type(expected_owner) is not str
        or expected_owner not in _OWNERS
        or type(expected_items) is not tuple
        or not _valid_view(SyntheticView(expected_owner, expected_items))
    ):
        return WorkerObservation("invalid_receipt")
    try:
        parsed = _decode_json(raw)
        if (
            type(parsed) is not dict
            or set(parsed) != {
                "schema", "kind", "owner", "status", "pending", "complete"
            }
            or parsed["schema"] != _VERSION
            or parsed["kind"] != "synthetic_only"
            or parsed["owner"] != expected_owner
            or parsed["status"] not in ("evaluated", "incomplete")
        ):
            return WorkerObservation("invalid_receipt")
        has_unknown = "fictional_unknown" in expected_items
        if has_unknown:
            if (
                parsed["status"] != "incomplete"
                or parsed["pending"] is not None
                or parsed["complete"] is not None
            ):
                return WorkerObservation("invalid_receipt")
            return WorkerObservation("synthetic_incomplete", expected_owner)
        pending = parsed["pending"]
        complete = parsed["complete"]
        if (
            parsed["status"] != "evaluated"
            or type(pending) is not int
            or type(complete) is not int
            or pending != expected_items.count("fictional_pending")
            or complete != expected_items.count("fictional_complete")
        ):
            return WorkerObservation("invalid_receipt")
        return WorkerObservation(
            "synthetic_evaluated", expected_owner, pending, complete
        )
    except (TypeError, ValueError, KeyError):
        return WorkerObservation("invalid_receipt")


def source_view_fingerprint(view: SyntheticView) -> str | None:
    """SHA-256 receipt for synthetic test input, NOT authentication."""
    encoded = encode_synthetic_view(view)
    return hashlib.sha256(encoded).hexdigest() if encoded is not None else None


def refuse_live_worker_access() -> WorkerObservation:
    """E3C2A has no live-data execution API or claimed OS confinement."""
    return WorkerObservation("live_confinement_unqualified")
