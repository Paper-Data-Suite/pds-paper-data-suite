"""Issue #24: fresh, bounded recent navigation over real Suite settings."""

from __future__ import annotations

from io import StringIO
from pathlib import Path

import pytest

from paper_data_suite.application_launching import ApplicationLaunchExecutionError
from paper_data_suite.applications import (
    ApplicationInventory,
    ApplicationLaunchStatus,
    ApplicationObservation,
)
from paper_data_suite.evergreen_local_compatibility import LocalInspectionError
from paper_data_suite.settings import record_recent_component, suite_settings_path
from paper_data_suite.teacher_experience_contracts import CoreTeacherContractObservation
from paper_data_suite.teacher_home import run_teacher_home


class Terminal(StringIO):
    def isatty(self) -> bool:
        return True


@pytest.fixture
def profile(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "profile"
    for key in ("HOME", "USERPROFILE", "LOCALAPPDATA", "APPDATA", "XDG_CONFIG_HOME"):
        monkeypatch.setenv(key, str(home))
    path = suite_settings_path()
    assert path.is_relative_to(home)
    return path


def _row(cid: str, status: ApplicationLaunchStatus) -> ApplicationObservation:
    return ApplicationObservation(
        component_id=cid,
        display_name=cid.title(),
        purpose="Synthetic application",
        distribution=cid,
        qualified_version="historical",
        installed_version="1.0",
        console_script_name=cid,
        console_script_target=f"{cid}.cli:main",
        status=status,
        reason="PRIVATE DETAIL",
        launcher_path=(
            Path("synthetic") if status is ApplicationLaunchStatus.AVAILABLE else None
        ),
    )


def _inventory(status: ApplicationLaunchStatus) -> ApplicationInventory:
    return ApplicationInventory((
        _row("meridian", status),
        _row("quillan", ApplicationLaunchStatus.AVAILABLE),
    ))


def _unexpected(*args: object) -> int:
    pytest.fail("unexpected launch or unrelated workflow")


def _drive(source, collect, launch=_unexpected) -> str:
    output = Terminal()
    code = run_teacher_home(
        input_stream=source, output=output, collect_inventory=collect,
        launch=launch, doctor=_unexpected, show_help=_unexpected,
        observe_contract=lambda: CoreTeacherContractObservation(
            False, frozenset(), False, False,
        ),
    )
    assert code == 0
    return output.getvalue()


def test_empty_distinct_from_invalid_history(profile: Path) -> None:
    def collect() -> ApplicationInventory:
        return _inventory(ApplicationLaunchStatus.AVAILABLE)

    text = _drive(Terminal("11\nr\nq\n"), collect)
    assert "No recent applications." in text
    assert "could not be read" not in text
    assert not profile.exists()
    record_recent_component("meridian")
    profile.write_bytes(b'{"invalid": true}')
    before = profile.read_bytes()
    text = _drive(Terminal("11\nr\nq\n"), collect)
    assert "Recent application settings could not be read" in text
    assert "No recent applications." not in text
    assert profile.read_bytes() == before


def test_fresh_entry_and_refresh(profile: Path) -> None:
    record_recent_component("meridian")
    before = profile.read_bytes()
    states = iter((
        ApplicationLaunchStatus.AVAILABLE,
        ApplicationLaunchStatus.NOT_INSTALLED,
        ApplicationLaunchStatus.AVAILABLE,
    ))
    text = _drive(Terminal("11\nr\nq\n"), lambda: _inventory(next(states)))
    sections = text.split("Paper Data Suite\nRecent Applications\n")
    assert len(sections) == 3
    assert "1. Meridian — not installed" in sections[1]
    assert "1. Meridian — available" in sections[2]
    assert profile.read_bytes() == before


@pytest.mark.parametrize("status", (
    ApplicationLaunchStatus.NOT_INSTALLED,
    ApplicationLaunchStatus.INCOMPATIBLE,
    ApplicationLaunchStatus.UNAVAILABLE,
))
def test_selection_rechecks_and_retains_other_rows(
    profile: Path, status: ApplicationLaunchStatus,
) -> None:
    record_recent_component("quillan")
    record_recent_component("meridian")
    before = profile.read_bytes()
    states = iter((
        ApplicationLaunchStatus.AVAILABLE,
        ApplicationLaunchStatus.AVAILABLE,
        status,
    ))
    text = _drive(Terminal("11\n1\nq\n"), lambda: _inventory(next(states)))
    assert "Meridian cannot be launched" in text
    assert "Next step:" in text
    assert "2. Quillan — available" in text
    assert "PRIVATE DETAIL" not in text
    assert profile.read_bytes() == before


def test_repaired_row_can_open_same_displayed_id(profile: Path) -> None:
    record_recent_component("meridian")
    states = iter((
        ApplicationLaunchStatus.NOT_INSTALLED,
        ApplicationLaunchStatus.NOT_INSTALLED,
        ApplicationLaunchStatus.AVAILABLE,
        ApplicationLaunchStatus.AVAILABLE,
    ))
    launched = []
    text = _drive(
        Terminal("11\n1\nq\n"), lambda: _inventory(next(states)),
        lambda cid: launched.append(cid) or 0,
    )
    assert launched == ["meridian"]
    assert "Returned from Meridian." in text


def test_history_change_requires_fresh_choice(profile: Path) -> None:
    record_recent_component("quillan")
    record_recent_component("meridian")

    class ChangedHistory(Terminal):
        def readline(self, size: int = -1) -> str:
            value = super().readline(size)
            if value == "1\n":
                record_recent_component("quillan")
            return value

    text = _drive(
        ChangedHistory("11\n1\nq\n"),
        lambda: _inventory(ApplicationLaunchStatus.AVAILABLE),
    )
    assert "Recent history changed. Choose again" in text
    assert "1. Quillan — available" in text
    assert "2. Meridian — available" in text


def test_history_becomes_unreadable_at_selection(profile: Path) -> None:
    record_recent_component("meridian")

    class ChangedHistory(Terminal):
        def readline(self, size: int = -1) -> str:
            value = super().readline(size)
            if value == "1\n":
                profile.write_bytes(b"invalid")
            return value

    text = _drive(
        ChangedHistory("11\n1\nq\n"),
        lambda: _inventory(ApplicationLaunchStatus.AVAILABLE),
    )
    assert "Recent application settings could not be read" in text
    assert profile.read_bytes() == b"invalid"


def test_inventory_failure_is_not_empty_history(profile: Path) -> None:
    record_recent_component("meridian")
    before = profile.read_bytes()
    calls = 0

    def collect() -> ApplicationInventory:
        nonlocal calls
        calls += 1
        if calls > 1:
            raise LocalInspectionError("PRIVATE PATH")
        return _inventory(ApplicationLaunchStatus.AVAILABLE)

    text = _drive(Terminal("11\n1\nq\n"), collect)
    assert "1. Meridian — unavailable" in text
    assert "could not establish launch eligibility" in text
    assert "No recent applications." not in text
    assert "PRIVATE PATH" not in text
    assert profile.read_bytes() == before


@pytest.mark.parametrize("failed_start", (False, True))
def test_failed_recent_launch_has_result_pause(
    profile: Path, failed_start: bool,
) -> None:
    record_recent_component("meridian")
    before = profile.read_bytes()
    called = []

    def launch(cid: str) -> int:
        called.append(cid)
        if failed_start:
            raise ApplicationLaunchExecutionError("PRIVATE PATH")
        return 1

    source = Terminal("11\n1\n:notes\n\nq\n")
    text = _drive(
        source, lambda: _inventory(ApplicationLaunchStatus.AVAILABLE), launch,
    )
    assert called == ["meridian"]
    assert "Application Result" in text
    assert "Enter / B / M: Teacher Home" in text
    assert "Choose Enter, B, M, or Q." in text
    assert "PRIVATE PATH" not in text
    assert source.read() == ""
    assert profile.read_bytes() == before
