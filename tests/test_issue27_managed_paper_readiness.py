"""Managed paper admission does not broaden producer or consent scope."""

from pathlib import Path

import pytest

from paper_data_suite import returned_paper_live_admission as live
from paper_data_suite import returned_paper_managed_readiness as managed


def test_candidate_runtime_scope() -> None:
    assert managed.MANAGED_RUNTIMES == {
        ("win-amd64", (3, 11)), ("win-amd64", (3, 13)),
        ("win-arm64", (3, 13)),
    }


@pytest.mark.parametrize("supported,ready,expected", [
    (False, False, "unsupported_runtime"),
    (True, False, "audit_refused"),
    (True, True, "admitted"),
])
def test_managed_admission_still_requires_current_readiness(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    supported: bool, ready: bool, expected: str,
) -> None:
    monkeypatch.setattr(live, "managed_installation", lambda: True)
    monkeypatch.setattr(live, "managed_host_supported", lambda: supported)
    calls = []

    def inspect(path: Path) -> bool:
        calls.append(path)
        return ready

    monkeypatch.setattr(live, "inspect_managed_paper_readiness", inspect)
    result = live.inspect_live_paper_admission(tmp_path)
    assert result.status == expected
    assert len(calls) == int(supported)
    assert result.qualified_modules == (
        frozenset({"scoreform", "quillan"}) if supported and ready else frozenset()
    )
    assert not result.can_skip_second_consent
    assert not result.source_retention_authorized
