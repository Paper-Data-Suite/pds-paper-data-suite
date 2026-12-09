"""Issue #24: installed recent-navigation acceptance on Windows x64/ARM64."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from scripts.issue63_installed_acceptance import (
    _CHILD,
    CASES,
    qualify,
)

# Reuse the exact #63 provisioning and ten baseline cases, then exercise only
# the changed navigation in the same disposable installed environment.
_EXTRA = r'''
from paper_data_suite.evergreen_local_application_inventory import (
    collect_local_launch_inventory,
)
from paper_data_suite.applications import ApplicationLaunchStatus

def drive(source, *, launch=refuse):
    out = Terminal()
    result = run_teacher_home(
        input_stream=source, output=out, launch=launch,
        doctor=refuse, show_help=refuse,
    )
    assert result == 0 and source.read() == ""
    return out.getvalue()

def open_meridian(component):
    assert component == "meridian"
    launched(component, marker="Teacher Settings / First-Time Setup")
    return 0

start("distinct_empty_and_unreadable")
before_root = snapshot(root)
before = settings.read_bytes()
view = home("11\nr\nb\nq\n")
assert "No recent applications." in view, view
assert "could not be read" not in view, view
assert settings.read_bytes() == before
settings.write_bytes(b"invalid")
view = home("11\nr\nq\n")
assert "Recent application settings could not be read" in view, view
assert "No recent applications." not in view, view
assert settings.read_bytes() == b"invalid"
command("settings", "reset")
history(())
assert snapshot(root) == before_root
assert workspace.load_workspace_config() == selection
done("distinct_empty_and_unreadable")

# Establish genuine application history once, then manipulate only a launcher
# in this disposable venv; never uninstall or modify the production environment.
launched("quillan", marker="Quillan")
launched("meridian", marker="Teacher Settings / First-Time Setup")
history(("meridian", "quillan"))
app = collect_local_launch_inventory().for_component("meridian")
assert app is not None and app.status is ApplicationLaunchStatus.AVAILABLE
launcher = app.launcher_path
assert launcher is not None and launcher.resolve().is_relative_to(scripts)
assert launcher.name == "meridian.exe"
hidden = launcher.with_name("meridian.exe.pds24-hidden")
assert launcher.is_file() and not hidden.exists()
launcher_hash = hashlib.sha256(launcher.read_bytes()).hexdigest()

def hide_launcher():
    assert launcher.is_file() and not hidden.exists()
    launcher.rename(hidden)

def restore_launcher():
    if hidden.exists():
        assert not launcher.exists()
        hidden.rename(launcher)
    assert hashlib.sha256(launcher.read_bytes()).hexdigest() == launcher_hash

start("refresh_and_reopen")
class RepairOnRefresh(Terminal):
    def readline(self, size=-1):
        line = super().readline(size)
        if line == "r\n":
            restore_launcher()
        return line

before = settings.read_bytes()
before_root = snapshot(root)
try:
    hide_launcher()
    view = drive(RepairOnRefresh("11\nr\n1\nq\n"), launch=open_meridian)
finally:
    restore_launcher()
assert "1. Meridian — launcher unavailable" in view, view
assert "1. Meridian — available" in view, view
assert "Returned from Meridian." in view, view
assert settings.read_bytes() == before
assert snapshot(root) == before_root
done("refresh_and_reopen")

start("stale_launcher_refusal")
class RemoveOnSelect(Terminal):
    def readline(self, size=-1):
        line = super().readline(size)
        if line == "1\n":
            hide_launcher()
        return line

before = settings.read_bytes()
try:
    view = drive(RemoveOnSelect("11\n1\nq\n"))
finally:
    restore_launcher()
assert "1. Meridian — available" in view, view
assert "Meridian cannot be launched (launcher unavailable)" in view, view
assert "Next step:" in view, view
assert "2. Quillan — available" in view, view
assert settings.read_bytes() == before
assert snapshot(root) == before_root
done("stale_launcher_refusal")

start("changed_history_requires_new_choice")
class ReorderOnSelect(Terminal):
    def readline(self, size=-1):
        line = super().readline(size)
        if line == "1\n":
            launched("quillan", marker="Quillan")
            history(("quillan", "meridian"))
        return line

reopens = []
def tracked_reopen(component):
    reopens.append(component)
    return open_meridian(component)

view = drive(ReorderOnSelect("11\n1\n2\nq\n"), launch=tracked_reopen)
assert reopens == ["meridian"], reopens
assert "Recent history changed. Choose again" in view, view
assert "1. Quillan — available" in view, view
assert "2. Meridian — available" in view, view
history(("meridian", "quillan"))
assert snapshot(root) == before_root
done("changed_history_requires_new_choice")

start("action_time_refusal_result_pause")
before = settings.read_bytes()
refusals = []
def refused_at_cli(component):
    assert component == "meridian"
    # The real CLI must refuse even though the preceding Home observation
    # succeeded. Return the genuine installed CLI result, not a simulated exit.
    try:
        hide_launcher()
        result = command("launch", component, status=1)
        assert "recent component context was not saved" not in result.stderr
        refusals.append(component)
        return result.returncode
    finally:
        restore_launcher()

view = home("11\n1\n:notes\n\nq\n", launch=refused_at_cli)
assert refusals == ["meridian"]
assert "Application Result" in view, view
assert "did not complete successfully" in view, view
assert "Enter / B / M: Teacher Home" in view, view
assert "Choose Enter, B, M, or Q." in view, view
assert settings.read_bytes() == before
assert snapshot(root) == before_root
assert workspace.load_workspace_config() == selection
done("action_time_refusal_result_pause")

start("read_only_refresh_no_owner_imports")
before = settings.read_bytes()
probe_code = """
import sys
from io import StringIO
from paper_data_suite.teacher_home import run_teacher_home
class Terminal(StringIO):
    def isatty(self):
        return True
def refuse(*args, **kwargs):
    raise AssertionError("unexpected action")
assert run_teacher_home(
    input_stream=Terminal("11\\nr\\nb\\nq\\n"), output=Terminal(),
    launch=refuse, doctor=refuse, show_help=refuse,
) == 0
assert not any(n.split('.')[0] in {
    'scoreform','quillan','concord','meridian','vitrine','portia'
} for n in sys.modules)
"""
probe = subprocess.run(
    [sys.executable, "-I", "-B", "-c", probe_code],
    capture_output=True, text=True, encoding="utf-8", errors="replace",
    timeout=90, check=False,
)
assert probe.returncode == 0, probe.stderr
assert settings.read_bytes() == before
assert snapshot(root) == before_root
assert workspace.load_workspace_config() == selection
assert sentinel.read_bytes() == b"fictional classroom evidence"
done("read_only_refresh_no_owner_imports")
'''

EXTRA_CASES = (
    "distinct_empty_and_unreadable",
    "refresh_and_reopen",
    "stale_launcher_refusal",
    "changed_history_requires_new_choice",
    "action_time_refusal_result_pause",
    "read_only_refresh_no_owner_imports",
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--architecture", choices=("win-amd64", "win-arm64"), required=True,
    )
    args = parser.parse_args()
    anchor = 'print("PDS63_RECEIPT="'
    if _CHILD.count(anchor) != 1:
        raise ValueError("baseline scenario receipt boundary changed")
    scenario = _CHILD.replace(anchor, _EXTRA + "\n" + anchor, 1)
    receipt = qualify(
        args.output, args.architecture,
        child_source=scenario.replace("PDS63_", "PDS24_"),
        cases=CASES + EXTRA_CASES,
        marker_prefix="PDS24",
    )
    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0 if receipt["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
