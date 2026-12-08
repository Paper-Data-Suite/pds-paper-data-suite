"""Issue #63: real settings files across the version-tolerant launch boundary."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from paper_data_suite import cli, settings_cli
from paper_data_suite.application_launching import (
    ApplicationLaunchExecutionError,
    ApplicationLaunchResult,
)
from paper_data_suite.applications import (
    ApplicationInventory,
    ApplicationLaunchStatus,
    ApplicationObservation,
)
from paper_data_suite.evergreen_local_compatibility import LocalInspectionError
from paper_data_suite.evergreen_local_registry import APPROVED_LAUNCHABLE_IDS
from paper_data_suite.settings import (
    SuiteSettingsReadError,
    SuiteSettingsSchemaError,
    load_suite_settings,
    record_recent_component,
    suite_settings_path,
)
from paper_data_suite.teacher_home import _load_recent_component_ids

_IDS = ("scoreform", "quillan", "concord", "meridian", "vitrine", "portia")


@pytest.fixture
def profile(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "profile"
    for key in ("HOME", "USERPROFILE", "LOCALAPPDATA", "APPDATA", "XDG_CONFIG_HOME"):
        monkeypatch.setenv(key, str(home))
    path = suite_settings_path()
    assert path.is_relative_to(home)
    return path


def _inventory(
    component_id: str,
    status: ApplicationLaunchStatus = ApplicationLaunchStatus.AVAILABLE,
) -> ApplicationInventory:
    return ApplicationInventory((
        ApplicationObservation(
            component_id=component_id,
            display_name=component_id.title(),
            purpose="Synthetic application",
            distribution=component_id,
            qualified_version="not listed",
            installed_version="1.0.0",
            console_script_name=component_id,
            console_script_target=f"{component_id}.cli:main",
            status=status,
            reason="synthetic observation",
            launcher_path=Path("synthetic-launcher") if (
                status is ApplicationLaunchStatus.AVAILABLE
            ) else None,
        ),
    ))


def _launch_result(app: ApplicationObservation, exit_code: int = 0):
    assert app.launcher_path is not None
    return ApplicationLaunchResult(
        app.component_id, app.display_name, app.launcher_path, exit_code,
    )


def test_current_registry_default_mru(profile: Path) -> None:
    assert APPROVED_LAUNCHABLE_IDS == frozenset(_IDS)
    assert load_suite_settings().recent_components == ()
    assert not profile.exists()
    for component_id in _IDS:
        record_recent_component(component_id)
    assert load_suite_settings().recent_components == tuple(reversed(_IDS[1:]))
    record_recent_component("meridian")
    expected = ("meridian", "portia", "vitrine", "concord", "quillan")
    assert _load_recent_component_ids() == expected
    assert json.loads(profile.read_text(encoding="utf-8")) == {
        "record_type": "paper_data_suite_settings",
        "schema_version": "1",
        "recent_components": list(expected),
    }


@pytest.mark.parametrize("component_id", ("meridian", "portia", "quillan"))
@pytest.mark.parametrize("exit_code", (0, 4))
def test_cli_launch_persists_real_file(
    profile: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str], component_id: str, exit_code: int,
) -> None:
    inventory = _inventory(component_id)
    monkeypatch.setattr(cli, "_resolved_inventory", lambda manifest: inventory)

    def launch(app: ApplicationObservation) -> ApplicationLaunchResult:
        assert not profile.exists()
        return _launch_result(app, exit_code)

    monkeypatch.setattr(cli, "launch_application", launch)
    assert cli.main(("launch", component_id)) == (0 if exit_code == 0 else 1)
    assert "recent component context was not saved" not in capsys.readouterr().err
    assert _load_recent_component_ids() == (component_id,)
    before = profile.read_bytes()
    monkeypatch.setattr(
        settings_cli, "collect_local_launch_inventory", lambda: inventory,
    )
    assert cli.main(("settings", "show")) == 0
    assert f"{component_id.title()} (available)" in capsys.readouterr().out
    assert profile.read_bytes() == before


@pytest.mark.parametrize("component_id", ("core", "unknown", "../meridian", "Meridian"))
def test_default_rejects_unapproved_ids(profile: Path, component_id: str) -> None:
    record_recent_component("meridian")
    before = profile.read_bytes()
    with pytest.raises(SuiteSettingsSchemaError):
        record_recent_component(component_id)
    assert profile.read_bytes() == before


def test_unavailable_and_failed_start_preserve_mru(
    profile: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    record_recent_component("portia")
    before = profile.read_bytes()
    unavailable = _inventory("meridian", ApplicationLaunchStatus.NOT_INSTALLED)
    monkeypatch.setattr(cli, "_resolved_inventory", lambda manifest: unavailable)

    def refuse(*args: object) -> ApplicationLaunchResult:
        pytest.fail("unavailable component was launched")

    monkeypatch.setattr(cli, "launch_application", refuse)
    assert cli.main(("launch", "meridian")) == 1
    assert profile.read_bytes() == before
    monkeypatch.setattr(
        cli, "_resolved_inventory", lambda manifest: _inventory("meridian"),
    )

    def failed(*args: object) -> ApplicationLaunchResult:
        raise ApplicationLaunchExecutionError("synthetic start failure")

    monkeypatch.setattr(cli, "launch_application", failed)
    assert cli.main(("launch", "meridian")) == 1
    assert profile.read_bytes() == before


def test_management_and_missing_application(
    profile: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    sentinel = workspace / "fictional-note.txt"
    sentinel.write_bytes(b"unchanged synthetic workspace")
    monkeypatch.setenv("PDS_WORKSPACE_ROOT", str(workspace))
    record_recent_component("meridian")
    monkeypatch.setattr(
        settings_cli, "collect_local_launch_inventory",
        lambda: _inventory("meridian", ApplicationLaunchStatus.NOT_INSTALLED),
    )
    before = profile.read_bytes()
    assert cli.main(("settings", "show")) == 0
    assert "Meridian (not installed)" in capsys.readouterr().out
    assert profile.read_bytes() == before
    assert cli.main(("settings", "clear-recent")) == 0
    assert _load_recent_component_ids() == ()
    record_recent_component("portia")
    assert cli.main(("settings", "reset")) == 0
    assert _load_recent_component_ids() == ()
    assert sentinel.read_bytes() == b"unchanged synthetic workspace"
    assert list(workspace.iterdir()) == [sentinel]


def test_malformed_history_is_not_implicitly_rewritten(profile: Path) -> None:
    record_recent_component("meridian")
    document = json.loads(profile.read_text(encoding="utf-8"))
    document["recent_components"].append("core")
    profile.write_text(json.dumps(document), encoding="utf-8")
    before = profile.read_bytes()
    with pytest.raises(SuiteSettingsReadError):
        _load_recent_component_ids()
    assert cli.main(("settings", "show")) == 1
    assert cli.main(("settings", "clear-recent")) == 1
    with pytest.raises(SuiteSettingsReadError):
        record_recent_component("portia")
    assert profile.read_bytes() == before
    assert cli.main(("settings", "reset")) == 0
    assert load_suite_settings().recent_components == ()


def test_inventory_failure_is_bounded_and_nonmutating(
    profile: Path, monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    record_recent_component("meridian")
    before = profile.read_bytes()

    def fail() -> ApplicationInventory:
        raise LocalInspectionError("synthetic metadata failure")

    monkeypatch.setattr(settings_cli, "collect_local_launch_inventory", fail)
    assert cli.main(("settings", "show")) == 1
    assert "current application status could not be resolved" in (
        capsys.readouterr().err
    )
    assert profile.read_bytes() == before
