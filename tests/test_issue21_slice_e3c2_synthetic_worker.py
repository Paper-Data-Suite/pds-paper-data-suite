"""E3C2A synthetic-only worker contract, replay and refusal tests.

Uses only fictional fixed strings. Actual worker subprocess never receives
teacher records, a selected workspace path or a native producer callback.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from paper_data_suite import module_attention_synthetic_worker as runner
from paper_data_suite import module_attention_worker_protocol as protocol

VIEW = protocol.SyntheticView(
    "scoreform", ("fictional_pending", "fictional_complete")
)


def _frame(payload: dict[str, object]) -> bytes:
    return json.dumps(payload, separators=(",", ":")).encode("utf-8")


def _valid_payload() -> dict[str, object]:
    return {
        "schema": protocol._VERSION,
        "kind": "synthetic_only",
        "owner": "scoreform",
        "items": ["fictional_pending"],
    }


def test_exact_fixed_synthetic_frame_and_response() -> None:
    encoded = protocol.encode_synthetic_view(VIEW)
    assert encoded is not None and len(encoded) <= protocol._MAX_BYTES
    parsed = protocol.decode_synthetic_view(encoded)
    assert parsed == VIEW
    reply = protocol.respond_to_synthetic_view(encoded)
    assert reply is not None
    result = protocol.decode_worker_response(
        reply, expected_owner=VIEW.owner, expected_items=VIEW.items
    )
    assert result.code == "synthetic_evaluated"
    assert result.owner == "scoreform"
    assert result.pending == 1
    assert result.complete == 1


@pytest.mark.parametrize(
    "owner", ["foreign", "portia", "", "../scoreform", "ScoreForm"]
)
def test_foreign_owner_does_not_create_wire_frame(owner: str) -> None:
    assert protocol.encode_synthetic_view(
        protocol.SyntheticView(owner, ("fictional_pending",))
    ) is None


@pytest.mark.parametrize(
    "items",
    [
        (),
        ("real_student_name",),
        ("fictional_pending", "../private"),
        ("fictional_pending", "C:\\teacher\\grades.csv"),
        ("fictional_pending",) * 17,
    ],
)
def test_invalid_or_oversized_values_are_rejected(
    items: tuple[str, ...],
) -> None:
    assert protocol.encode_synthetic_view(
        protocol.SyntheticView("scoreform", items)
    ) is None


@pytest.mark.parametrize(
    "change",
    [
        {"kind": "live_workspace"},
        {"workspace": "/home/teacher/student_records"},
        {"file": "C:\\teacher\\grades.csv"},
        {"student": "Private Student"},
        {"owner": "meridian"},
        {"items": ["fictional_pending", "unexpected_free_text"]},
        {"schema": "v2"},
    ],
)
def test_unexpected_wire_fields_and_real_data_refused(
    change: dict[str, object],
) -> None:
    payload = _valid_payload()
    payload.update(change)
    assert protocol.decode_synthetic_view(_frame(payload)) is None


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"\xff",
        b"0" * (protocol._MAX_BYTES + 1),
        b'{"schema":"pds21.synthetic-view.v1","schema":"duplicate"}',
        b'{"schema":NaN}',
        b"true",
        b"[]",
        b"null",
    ],
)
def test_invalid_frames_refuse_without_free_text(raw: bytes) -> None:
    assert protocol.decode_synthetic_view(raw) is None
    assert protocol.respond_to_synthetic_view(raw) is None


def test_unknown_source_never_returns_zero_count_all_clear() -> None:
    view = protocol.SyntheticView(
        "quillan", ("fictional_pending", "fictional_unknown")
    )
    encoded = protocol.encode_synthetic_view(view)
    assert encoded is not None
    reply = protocol.respond_to_synthetic_view(encoded)
    assert reply is not None
    result = protocol.decode_worker_response(
        reply, expected_owner="quillan", expected_items=view.items
    )
    assert result.code == "synthetic_incomplete"
    assert result.pending is None
    assert result.complete is None


def test_malformed_or_forged_receipts_cannot_fake_completion() -> None:
    frame = protocol.encode_synthetic_view(VIEW)
    assert frame is not None
    good = protocol.respond_to_synthetic_view(frame)
    assert good is not None
    receipt = json.loads(good)
    for key, value in (
        ("owner", "concord"),
        ("status", "incomplete"),
        ("pending", 0),
        ("pending", True),
        ("complete", "1"),
        ("kind", "live_workspace"),
    ):
        forged = dict(receipt)
        forged[key] = value
        outcome = protocol.decode_worker_response(
            _frame(forged), expected_owner="scoreform",
            expected_items=VIEW.items,
        )
        assert outcome.code == "invalid_receipt"


def test_duplicate_json_result_key_refused() -> None:
    view = protocol.SyntheticView("scoreform", ("fictional_pending",))
    frame = protocol.encode_synthetic_view(view)
    assert frame is not None
    reply = protocol.respond_to_synthetic_view(frame)
    assert reply is not None
    broken = reply[:-1] + b',"owner":"foreign"}'
    result = protocol.decode_worker_response(
        broken, expected_owner=view.owner, expected_items=view.items
    )
    assert result.code == "invalid_receipt"


def test_live_worker_admission_fails_closed() -> None:
    outcome = protocol.refuse_live_worker_access()
    assert outcome.code == "live_confinement_unqualified"
    assert outcome.owner is None
    assert outcome.pending is None


def test_synthetic_fingerprint_is_not_authentication() -> None:
    encoded = protocol.encode_synthetic_view(VIEW)
    assert encoded is not None
    assert protocol.source_view_fingerprint(VIEW) == hashlib.sha256(
        encoded
    ).hexdigest()


def test_actual_clean_subprocess_exchanges_fictional_frame(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    canary = tmp_path / "PRIVATE_LOCAL_CANARY"
    canary.write_bytes(b"FICTIONAL_ONLY")
    initial = hashlib.sha256(canary.read_bytes()).hexdigest()

    observation = runner.run_synthetic_worker(VIEW)
    assert observation.code == "synthetic_evaluated"
    assert observation.pending == 1
    assert observation.complete == 1
    assert hashlib.sha256(canary.read_bytes()).hexdigest() == initial
    assert sorted(entry.name for entry in tmp_path.iterdir()) == [
        "PRIVATE_LOCAL_CANARY"
    ]


def test_real_worker_preserves_unknown_as_incomplete() -> None:
    result = runner.run_synthetic_worker(
        protocol.SyntheticView(
            "concord", ("fictional_unknown", "fictional_complete")
        )
    )
    assert result.code == "synthetic_incomplete"
    assert result.pending is None


def test_worker_environment_does_not_forward_credentials(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PDS_WORKSPACE_ROOT", "PRIVATE_WORKSPACE")
    monkeypatch.setenv("PYTHONPATH", "PRIVATE_MODULES")
    monkeypatch.setenv("GITHUB_TOKEN", "PRIVATE_TOKEN")
    monkeypatch.setenv("OPENAI_API_KEY", "PRIVATE_API_KEY")
    env = runner._worker_environment(tmp_path)
    assert env["HOME"] == str(tmp_path)
    assert env["PYTHONNOUSERSITE"] == "1"
    for name in (
        "PDS_WORKSPACE_ROOT", "PYTHONPATH", "GITHUB_TOKEN", "OPENAI_API_KEY"
    ):
        assert name not in env


def test_worker_timeout_returns_fixed_status(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def timed_out(*args: object, **kwargs: object) -> object:
        raise subprocess.TimeoutExpired(cmd="fictional", timeout=1)

    monkeypatch.setattr(runner.subprocess, "run", timed_out)
    outcome = runner.run_synthetic_worker(VIEW)
    assert outcome.code == "worker_timed_out"
    assert outcome.owner is None


def test_worker_error_does_not_expose_private_exception(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def broken(*args: object, **kwargs: object) -> object:
        raise OSError("PRIVATE_TEACHER_DATA")

    monkeypatch.setattr(runner.subprocess, "run", broken)
    outcome = runner.run_synthetic_worker(VIEW)
    assert outcome.code == "worker_failed"
    assert "PRIVATE_TEACHER_DATA" not in repr(outcome)


def test_source_worker_never_imports_or_invokes_native_producers() -> None:
    from inspect import getsource

    from scripts import issue21_e3c2_synthetic_worker as script

    source = getsource(script)
    assert "invoke_module_attention" not in source
    assert "diagnose_selected_core_provider" not in source
    assert "scoreform." not in source
    assert "quillan." not in source
    assert "concord." not in source
    assert "workspace_root" not in source
