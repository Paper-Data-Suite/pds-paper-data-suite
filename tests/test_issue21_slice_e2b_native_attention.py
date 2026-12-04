"""Suite #21 E2B: nonexecuting native callback acceptance/refusal tests.

Tests use synthetic injected receipts; no dependency download, wheel
installation, real provider import or teacher workspace access occurs here.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from scripts import issue21_native_attention_acceptance as native
from scripts.issue16_official_wheel_acceptance import OfficialWheel, WheelEvidence


def _verified(_directory: Path, spec: OfficialWheel) -> WheelEvidence:
    return WheelEvidence(
        component=spec.component,
        version=spec.version,
        sha256=spec.digest,
        status="verified_metadata",
    )


def _accepted(
    _directory: Path, specs: tuple[OfficialWheel, ...],
) -> native.NativeObservation:
    assert tuple(spec.component for spec in specs) == (
        "core", "scoreform", "quillan", "concord"
    )
    assert tuple(spec.version for spec in specs) == (
        "0.6.7", "0.13.0", "0.10.6", "0.3.4"
    )
    return native.NativeObservation(
        "native_evaluated_read_only",
        tuple(
            f"{owner}:provider.valid:module_operations.evaluated"
            for owner in native._OWNERS
        ),
    )


def test_four_pinned_releases_required_before_any_execute(
    tmp_path: Path,
) -> None:
    calls: list[str] = []

    def inspector(root: Path, spec: OfficialWheel) -> WheelEvidence:
        assert root == tmp_path
        calls.append(spec.component)
        return _verified(root, spec)

    result = native.inspect_native_attention(
        tmp_path, wheel_inspector=inspector, execute=_accepted
    )
    assert result.accepted
    assert calls == ["core", "scoreform", "quillan", "concord"]


@pytest.mark.parametrize("bad", ("core", "scoreform", "quillan", "concord"))
def test_bad_published_wheel_refuses_before_download_or_load(
    tmp_path: Path, bad: str,
) -> None:
    called: list[str] = []

    def inspector(root: Path, spec: OfficialWheel) -> WheelEvidence:
        if spec.component == bad:
            return WheelEvidence(
                component=spec.component, version=spec.version,
                sha256="wrong_sha", status="verified_metadata",
            )
        return _verified(root, spec)

    def forbidden(
        root: Path, specs: tuple[OfficialWheel, ...],
    ) -> native.NativeObservation:
        called.append("download")
        return _accepted(root, specs)

    result = native.inspect_native_attention(
        tmp_path, wheel_inspector=inspector, execute=forbidden
    )
    assert result.code == "wheel_evidence_unverified"
    assert called == []


@pytest.mark.parametrize(
    "observed",
    [
        native.NativeObservation("native_evaluated_read_only"),
        native.NativeObservation(
            "native_evaluated_read_only",
            ("scoreform:provider.valid:module_operations.evaluated",),
        ),
        native.NativeObservation(
            "native_evaluated_read_only",
            (
                "scoreform:provider.valid:module_operations.evaluated",
                "quillan:provider.valid:module_operations.evaluated",
                "portia:provider.valid:module_operations.evaluated",
            ),
        ),
        native.NativeObservation(
            "native_evaluated_read_only",
            (
                "scoreform:provider.valid:module_operations.evaluated",
                "quillan:provider.failed:module_operations.evaluated",
                "concord:provider.valid:module_operations.evaluated",
            ),
        ),
        native.NativeObservation(
            "native_attention_unavailable",
            ("scoreform:PRIVATE_STUDENT_TEXT",),
        ),
        native.NativeObservation(
            "dependency_download_failed",
            ("scoreform:provider.valid:module_operations.evaluated",),
        ),
    ],
)
def test_malformed_or_forged_receipts_fail_closed(
    tmp_path: Path, observed: native.NativeObservation,
) -> None:
    def fake(
        root: Path, specs: tuple[OfficialWheel, ...],
    ) -> native.NativeObservation:
        return observed

    result = native.inspect_native_attention(
        tmp_path, wheel_inspector=_verified, execute=fake
    )
    assert result.code == "native_result_invalid"
    assert result.owners == ()


def test_partial_owner_failures_stay_independent(tmp_path: Path) -> None:
    def fake(
        root: Path, specs: tuple[OfficialWheel, ...],
    ) -> native.NativeObservation:
        return native.NativeObservation(
            "native_attention_unavailable",
            (
                "scoreform:provider.valid:module_operations.evaluated",
                "quillan:provider.valid:module_operations.evaluation_unavailable",
                "concord:provider.valid:module_operations.evaluated",
            ),
        )

    result = native.inspect_native_attention(
        tmp_path, wheel_inspector=_verified, execute=fake
    )
    assert result.code == "native_attention_unavailable"
    assert not result.accepted
    assert result.owners[1].startswith("quillan:")
    assert len(result.owners) == 3


def test_native_report_only_accepts_exact_owner_fixed_codes() -> None:
    result = {
        "owner": "scoreform",
        "diagnostic": "provider.valid",
        "invocation": "module_operations.evaluated",
        "called": True,
        "summaries": 0,
        "notices": 0,
    }
    output = "untrusted printable owner text\n" + native._MARKER + json.dumps(result)
    assert native._decode_native("scoreform", output) == (
        "scoreform:provider.valid:module_operations.evaluated"
    )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("owner", "quillan"),
        ("diagnostic", "PRIVATE_STUDENT_ID"),
        ("invocation", "module_operations.foreign"),
        ("called", False),
        ("summaries", -1),
        ("summaries", 33),
        ("notices", 17),
        ("notices", True),
    ],
)
def test_invalid_callback_receipts_cannot_leak(
    field: str, value: object,
) -> None:
    row: dict[str, object] = {
        "owner": "scoreform", "diagnostic": "provider.valid",
        "invocation": "module_operations.evaluated",
        "called": True, "summaries": 0, "notices": 0,
    }
    row[field] = value
    assert native._decode_native(
        "scoreform", native._MARKER + json.dumps(row)
    ) is None


def test_partial_notice_cannot_qualify_as_complete() -> None:
    row = {
        "owner": "scoreform", "diagnostic": "provider.valid",
        "invocation": "module_operations.evaluated", "called": True,
        "summaries": 0, "notices": 1,
    }
    decoded = native._decode_native(
        "scoreform", native._MARKER + json.dumps(row)
    )
    assert decoded == "scoreform:provider.valid:evaluated_partial"
    assert native._valid_owner_receipt("scoreform", decoded)


def test_unavailable_with_notice_remains_unknown_not_zero() -> None:
    row = {
        "owner": "quillan", "diagnostic": "provider.valid",
        "invocation": "module_operations.evaluation_unavailable",
        "called": True, "summaries": 0, "notices": 1,
    }
    decoded = native._decode_native(
        "quillan", native._MARKER + json.dumps(row)
    )
    assert decoded == (
        "quillan:provider.valid:module_operations.evaluation_unavailable"
    )
    assert native._valid_owner_receipt("quillan", decoded)


def test_private_forged_failure_text_is_rejected_even_with_three_rows(
    tmp_path: Path,
) -> None:
    def forged(
        _root: Path, _specs: tuple[OfficialWheel, ...],
    ) -> native.NativeObservation:
        return native.NativeObservation(
            "native_attention_unavailable",
            (
                "scoreform:PRIVATE_STUDENT_TEXT",
                "quillan:provider.valid:module_operations.evaluated",
                "concord:provider.valid:module_operations.evaluated",
            ),
        )

    observed = native.inspect_native_attention(
        tmp_path, wheel_inspector=_verified, execute=forged
    )
    assert observed.code == "native_result_invalid"
    assert observed.owners == ()


def test_duplicate_private_marker_and_extra_key_refused() -> None:
    row = {
        "owner": "quillan",
        "diagnostic": "provider.valid",
        "invocation": "module_operations.evaluated",
        "called": True,
        "summaries": 0,
        "notices": 0,
    }
    marker = native._MARKER + json.dumps(row)
    assert native._decode_native("quillan", marker + "\n" + marker) is None
    row["private_payload"] = "STUDENT_NAME"
    assert native._decode_native(
        "quillan", native._MARKER + json.dumps(row)
    ) is None


def test_absent_or_inaccessible_synthetic_root_is_refused(
    tmp_path: Path,
) -> None:
    with pytest.raises(ValueError):
        native._snapshot(tmp_path / "missing")
    marker = tmp_path / "synthetic_canary.txt"
    marker.write_bytes(b"TEST_CANARY")
    recorded = native._snapshot(tmp_path)
    marker.write_bytes(b"MODIFIED")
    assert recorded != native._snapshot(tmp_path)
    marker.unlink()
    assert recorded != native._snapshot(tmp_path)


def test_new_directory_and_noncanonical_links_are_detected(
    tmp_path: Path,
) -> None:
    before = native._snapshot(tmp_path)
    (tmp_path / "new_directory").mkdir()
    assert native._snapshot(tmp_path) != before
    link = tmp_path / "noncanonical_link"
    try:
        link.symlink_to(tmp_path / "new_directory", target_is_directory=True)
    except (NotImplementedError, OSError):
        pytest.skip("Host does not permit synthetic directory symlink")
    with pytest.raises(ValueError):
        native._snapshot(tmp_path)


def test_snapshot_is_content_digest_not_only_file_count(
    tmp_path: Path,
) -> None:
    item = tmp_path / "canary.bin"
    item.write_bytes(b"synthetic_original")
    first = native._snapshot(tmp_path)
    expected = hashlib.sha256(b"synthetic_original").hexdigest()
    assert any(expected in row for row in first)
    item.write_bytes(b"synthetic_modified")
    second = native._snapshot(tmp_path)
    assert first != second


def test_cli_requires_both_network_and_native_opt_ins(
    tmp_path: Path,
) -> None:
    for args in (
        [],
        ["--wheelhouse", str(tmp_path)],
        [
            "--wheelhouse", str(tmp_path),
            "--run-native-attention",
        ],
        [
            "--wheelhouse", str(tmp_path),
            "--allow-index-dependencies",
        ],
    ):
        with pytest.raises(SystemExit) as failure:
            native.main(args)
        assert failure.value.code == 2


def test_child_uses_public_exact_owner_diagnosis_and_never_readiness() -> None:
    assert "diagnose_selected_core_provider" in native._NATIVE
    assert "invoke_module_attention" in native._NATIVE
    assert "invoke_module_readiness" not in native._NATIVE
    assert "diagnose_core_providers(" not in native._NATIVE
    assert "paper_data_suite" not in native._NATIVE
    assert "PDS_WORKSPACE_ROOT" in native._NATIVE
    assert "2026-2027" in native._SETUP
    assert "synthetic_canary" in native._SETUP
