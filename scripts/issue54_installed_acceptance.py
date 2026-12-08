"""Issue #54: installed Notes lifecycle and custody acceptance on Windows x64/ARM64."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import sysconfig
import tempfile
import zipfile
from pathlib import Path
from typing import Any

from scripts.issue65_arm64_baseline import (
    REPO,
    download_verified,
    isolated_env,
    pe_machine,
    read_contract,
    run,
    sha256,
    wheel_url,
)

# Executed only in a fresh installed environment, never in the source checkout.
_CHILD = r'''
import hashlib
import importlib
import importlib.metadata as metadata
import json
import os
import sys
import sysconfig
from io import StringIO
from pathlib import Path

from pds_core import workspace
from pds_core.notes_service import edit_note, create_note
from pds_core.notes_storage import (
    NotesConflictError, get_note, list_notes, notes_dir, search_notes,
)
from pds_core.school_years import get_active_school_year
from paper_data_suite import cli
from paper_data_suite.teacher_home import run_teacher_home
from paper_data_suite.workspace_backup import (
    create_workspace_backup, plan_workspace_backup,
)
from paper_data_suite.workspace_backup_verification import verify_workspace_backup
from paper_data_suite.workspace_restore import (
    plan_workspace_restore, restore_workspace_backup,
)

root = Path.cwd() / "synthetic-workspace"
alternate = Path.cwd() / "alternate-workspace"

assert sys.flags.isolated
prefix = Path(sys.prefix).resolve()
assert prefix != Path(sys.base_prefix).resolve()
pins = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
versions = {}
for pin in pins:
    name = pin["distribution"]
    assert metadata.version(name) == pin["version"], name
    module = importlib.import_module(pin["package"])
    assert Path(module.__file__).resolve().is_relative_to(prefix), name
    versions[name] = metadata.version(name)

def start(name):
    print("PDS54_CASE_STARTED=" + name, flush=True)

def completed(name):
    print("PDS54_CASE_PASSED=" + name, flush=True)

def refuse(*args, **kwargs):
    raise AssertionError("unexpected unrelated Suite action")

class Terminal(StringIO):
    def __init__(self, text="", before_save=None):
        super().__init__(text)
        self.before_save = before_save

    def isatty(self):
        return True

    def readline(self, *args):
        value = super().readline(*args)
        if value.rstrip("\r\n") == ":save" and self.before_save is not None:
            callback, self.before_save = self.before_save, None
            callback()
        return value

def visit(choices, *, expected=(), before_save=None):
    terminal = Terminal("\n".join(choices) + "\n", before_save)
    output = Terminal()
    try:
        result = run_teacher_home(
            input_stream=terminal, output=output, launch=refuse,
            doctor=refuse, show_help=refuse, recent=lambda: (),
        )
        text = output.getvalue()
        assert result == 0, "Suite exit"
        assert "Notes & Tasks — available" in text
        assert terminal.read() == "", "unconsumed input"
        assert "Changes may have been made" not in text
        for marker in expected:
            assert marker in text, marker
    except BaseException:
        # All output is fictional. No production workspace is accessible
        # through these explicit synthetic profiles and selection variables.
        print(output.getvalue()[-16000:], file=sys.stderr)
        raise
    return text

def snapshot(path):
    return {
        str(item.relative_to(path)):
        hashlib.sha256(item.read_bytes()).hexdigest() if item.is_file() else "dir"
        for item in path.rglob("*")
    }

def category(name):
    found = [note for note in list_notes(root, include_archived=True)
             if note.category == name]
    assert len(found) == 1
    return found[0]

def conflict_refused(path):
    try:
        list_notes(path, include_archived=True)
    except NotesConflictError:
        return
    raise AssertionError("conflict did not refuse authoritative read")

assert not any(k.upper().startswith("PDS_") for k in os.environ)
workspace.ensure_workspace_root(root)
workspace.ensure_workspace_root(alternate)
workspace.save_workspace_root(alternate)
os.environ["PDS_WORKSPACE_ROOT"] = str(root)
assert workspace.resolve_workspace_root() == root.resolve()
assert workspace.load_workspace_config().workspace_root == alternate.resolve()
assert get_active_school_year(root) is None

start("readonly_entry")
before = snapshot(root)
visit(["8", "3", "B", "B", "q"], expected=("No Notes yet",))
assert snapshot(root) == before
assert not notes_dir(root).exists()
completed("readonly_entry")

start("capture_multiple")
visit(["8", "1", "1", "Synthetic idea", ":save",
       "1", "2", "Synthetic task", "B", "M", "Q", ":notes", ":save",
       "1", "3", "Synthetic reflection", ":save", "B", "", "q"],
      expected=("Durability: committed", "Affected Core scopes: notes"))
assert category("idea").text == "Synthetic idea"
assert category("reflection").text == "Synthetic reflection"
task = category("task")
assert task.text == "Synthetic task\nB\nM\nQ\n:notes"
assert all(n.revision == 1 and n.context is None
           for n in list_notes(root, include_archived=True))
assert len(list_notes(root)) == 3
completed("capture_multiple")

start("search_filter")
before = snapshot(root)
visit(["8", "2", "1", "B", "B", "4", "Synthetic", "F",
       "reflection", "all", "*", "*", "*", "1", "B", "B", "B", "q"],
      expected=("Open Tasks", "Filters updated.", "Reflection Detail"))
assert snapshot(root) == before
completed("search_filter")

start("edit_task_lifecycle")
visit(["8", "2", "1", "1", "Synthetic task revised", ":save",
       "2", "B", "B", "B", "", "q"], expected=("Durability: committed",))
task = get_note(task.note_id, root)
assert task.text == "Synthetic task revised" and task.completed and task.revision == 3
visit(["8", "5", "1", "2", "B", "B", "B", "", "q"],
      expected=("Archived / Completed", "Durability: committed"))
task = get_note(task.note_id, root)
assert not task.completed and task.revision == 4
completed("edit_task_lifecycle")

start("archive_restore")
idea = category("idea")
visit(["8", "4", "Synthetic idea", "1", "3", "Y", "B", "B", "B", "", "q"],
      expected=("Durability: committed",))
assert get_note(idea.note_id, root).archived
visit(["8", "5", "1", "3", "Y", "B", "B", "B", "", "q"],
      expected=("Durability: committed",))
idea = get_note(idea.note_id, root)
assert not idea.archived and idea.revision == 3
completed("archive_restore")

start("cross_consumer")
found = search_notes("Synthetic task revised", root)
assert len(found) == 1 and found[0] == task
task = edit_note(task.note_id, "Independent Core edit",
                 expected_revision=task.revision, workspace_root=root)
assert task.revision == 5
visit(["8", "2", "1", "B", "B", "B", "q"],
      expected=("Independent Core edit", "Revision: 5"))
assert get_note(task.note_id, root) == task and len(list_notes(root)) == 3
completed("cross_consumer")

start("shortcut_returns")
before = snapshot(root)
for prefix_choices, title in (
    ([], "Teacher Home"), (["h"], "Teacher Home Help"),
    (["11"], "Recent Applications"), (["12"], "Help & Diagnostics"),
):
    text = visit(prefix_choices + ["  :NoTeS  ", "B", "q"],
                 expected=(":notes — Open Notes & Tasks", "Quick Capture", title))
    # Return redraws the actual caller. Nested choices must not replay.
    assert text.count(title) >= 2
    visit(prefix_choices + [":notes", "M", "q"], expected=("Quick Capture",))
    visit(prefix_choices + [":notes", "Q"], expected=("Leaving Paper Data Suite.",))
assert snapshot(root) == before
completed("shortcut_returns")

start("cancel_preserves_save")
visit(["8", "1", "3", "Synthetic confirmed before EOF", ":save"],
      expected=("Notes session cancelled. Earlier confirmed saves remain saved.",
                "Durability: committed"))
assert len(search_notes("Synthetic confirmed before EOF", root)) == 1
before = snapshot(root)
visit(["8", "1", "1", "Synthetic discarded draft", ":cancel", "B", "q"],
      expected=("Draft cancelled. Nothing was saved.",))
assert snapshot(root) == before
completed("cancel_preserves_save")

start("workspace_selection")
before = snapshot(root)
assert not notes_dir(alternate).exists()
def switch():
    os.environ["PDS_WORKSPACE_ROOT"] = str(alternate)

visit(["8", "1", "1", "Synthetic stale workspace draft", ":save",
       "B", "", "q"],
      expected=("selected workspace changed", "Unsaved text"),
      before_save=switch)
assert snapshot(root) == before and not notes_dir(alternate).exists()
visit(["8", "1", "1", "Synthetic alternate only", ":save", "B", "", "q"],
      expected=("Durability: committed",))
assert len(search_notes("Synthetic alternate only", alternate)) == 1
assert not search_notes("Synthetic alternate only", root)
del os.environ["PDS_WORKSPACE_ROOT"]
assert workspace.resolve_workspace_root() == alternate.resolve()
os.environ["PDS_WORKSPACE_ROOT"] = str(root)
completed("workspace_selection")

start("stale_revision")
def external_edit():
    edit_note(task.note_id, "External revision wins",
              expected_revision=task.revision, workspace_root=root)

visit(["8", "2", "1", "1", "Synthetic stale replacement", ":save",
       "B", "B", "", "q"],
      expected=("This note changed elsewhere", "Unsaved text"),
      before_save=external_edit)
current = get_note(task.note_id, root)
assert current.revision == 6 and current.text == "External revision wins"
assert not search_notes("Synthetic stale replacement", root)
completed("stale_revision")

start("conflict_and_malformed")
canonical = notes_dir(root) / (task.note_id + ".json")
original = canonical.read_bytes()
conflict = notes_dir(root) / (task.note_id + "-conflicted-copy.json")
conflict.write_bytes(original + b"\n")
before = snapshot(root)
visit(["8", "", "q"],
      expected=("sync-conflicted Notes file needs review", "Notes unavailable"))
assert snapshot(root) == before
conflict_refused(root)
# Malformed canonical content in a separate workspace, not a conflict copy.
bad = notes_dir(alternate) / (
    search_notes("Synthetic alternate only", alternate)[0].note_id + ".json"
)
bad.write_bytes(b"{malformed fictional record")
os.environ["PDS_WORKSPACE_ROOT"] = str(alternate)
bad_before = snapshot(alternate)
visit(["8", "", "q"], expected=("Notes could not be read", "Notes unavailable"))
assert snapshot(alternate) == bad_before
os.environ["PDS_WORKSPACE_ROOT"] = str(root)
completed("conflict_and_malformed")

start("backup_restore")
before = snapshot(root)
plan = plan_workspace_backup(Path.cwd() / "backups")
assert plan.core_version == "0.6.7"
backup = create_workspace_backup(plan)
verified = verify_workspace_backup(backup.final_backup_root)
assert verified.manifest_sha256 == backup.manifest_sha256
relative = canonical.relative_to(root)
conflict_relative = conflict.relative_to(root)
assert (backup.payload_root / relative).read_bytes() == original
assert (backup.payload_root / conflict_relative).read_bytes() == conflict.read_bytes()
restore = restore_workspace_backup(plan_workspace_restore(
    backup.final_backup_root, Path.cwd() / "restored-workspace",
))
assert snapshot(restore.destination_root) == before
assert snapshot(root) == before
assert workspace.resolve_workspace_root() == root.resolve()
conflict_refused(restore.destination_root)
completed("backup_restore")

start("cli_entry")
before = snapshot(root)
previous_in, previous_out = sys.stdin, sys.stdout
try:
    sys.stdin, sys.stdout = Terminal("q\n"), Terminal()
    assert cli.main(()) == 0
    assert "Notes & Tasks — available" in sys.stdout.getvalue()
    sys.stdin, sys.stdout = StringIO(""), StringIO()
    assert cli.main(()) == 0
    assert "usage: pds" in sys.stdout.getvalue()
finally:
    sys.stdin, sys.stdout = previous_in, previous_out
assert snapshot(root) == before
completed("cli_entry")

print("PDS54_RECEIPT=" + json.dumps({
    "architecture": sysconfig.get_platform(), "python": sys.version.split()[0],
    "versions": versions,
}), flush=True)
'''

CASES = (
    "readonly_entry", "capture_multiple", "search_filter", "edit_task_lifecycle",
    "archive_restore", "cross_consumer", "shortcut_returns", "cancel_preserves_save",
    "workspace_selection", "stale_revision", "conflict_and_malformed",
    "backup_restore", "cli_entry",
)


def qualify(output: Path, expected_arch: str) -> dict[str, Any]:
    output = output.resolve()
    if output.exists() or output.is_relative_to(REPO.resolve()):
        raise ValueError("output must be a new directory outside the checkout")
    if (
        sys.platform != "win32"
        or sysconfig.get_platform() != expected_arch
        or pe_machine(Path(sys.executable)) != {
            "win-amd64": 0x8664, "win-arm64": 0xAA64,
        }[expected_arch]
    ):
        raise ValueError("unexpected seed interpreter architecture")
    output.mkdir(parents=True)
    receipt: dict[str, Any] = {
        "schema": 1, "status": "FAIL", "stage": "provision",
        "architecture": expected_arch, "cases": [],
        "production_modified": False,
    }
    try:
        with tempfile.TemporaryDirectory(prefix="pds54-", dir=output) as temp:
            base = Path(temp)
            home = base / "profile"
            home.mkdir()
            network = isolated_env(home, network=True)
            offline = isolated_env(home)
            wheels = base / "wheels"
            wheels.mkdir()
            python = base / "venv" / "Scripts" / "python.exe"
            # Build from a tracked, clean Git snapshot, not the active environment.
            if run(
                ["git", "status", "--porcelain"], cwd=REPO, env=network,
            ).stdout.strip():
                raise ValueError("source checkout is not clean")
            receipt["commit"] = run(
                ["git", "rev-parse", "HEAD"], cwd=REPO, env=network,
            ).stdout.strip()
            archive = base / "source.zip"
            run(
                ["git", "archive", "--format=zip", "-o", str(archive), "HEAD"],
                cwd=REPO, env=network,
            )
            source = base / "source"
            with zipfile.ZipFile(archive) as zipped:
                zipped.extractall(source)
            run(
                [sys.executable, "-I", "-B", "-m", "venv", str(base / "venv")],
                cwd=base, env=network,
            )
            pip = [str(python), "-I", "-B", "-m", "pip"]
            run(
                pip + ["wheel", "--no-deps", "--no-cache-dir", "--wheel-dir",
                       str(wheels), str(source)],
                cwd=base, env=network, timeout=300,
            )
            candidates = list(wheels.glob("paper_data_suite-*.whl"))
            if len(candidates) != 1:
                raise ValueError("expected exactly one Suite candidate wheel")
            receipt["suite_wheel_sha256"] = sha256(candidates[0])
            pins = read_contract()["candidate"]["distributions"]
            for pin in pins:
                if pin["role"] == "suite":
                    continue
                download_verified(
                    wheel_url(pin), wheels / pin["wheel"], pin["sha256"],
                )
            run(
                pip + ["install", "--only-binary=:all:", "--no-cache-dir"]
                + [str(path) for path in sorted(wheels.glob("*.whl"))],
                cwd=base, env=network, timeout=600,
            )
            run(pip + ["check"], cwd=base, env=offline)
            if pe_machine(python) != pe_machine(Path(sys.executable)):
                raise ValueError("child interpreter architecture mismatch")
            receipt["stage"] = "functional"
            script = base / "installed_scenario.py"
            script.write_text(_CHILD, encoding="utf-8")
            pin_file = base / "pins.json"
            pin_file.write_text(json.dumps(pins), encoding="utf-8")
            result = subprocess.run(
                [str(python), "-I", "-B", str(script), str(pin_file)],
                cwd=base, env=offline, stdin=subprocess.DEVNULL,
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=300, check=False,
            )
            (output / "synthetic.log").write_text(
                result.stdout + "\n" + result.stderr, encoding="utf-8",
            )
            passed = [
                line.removeprefix("PDS54_CASE_PASSED=")
                for line in result.stdout.splitlines()
                if line.startswith("PDS54_CASE_PASSED=")
            ]
            receipt["cases"] = [
                {"case": case, "status": "PASS" if case in passed else "NOT_PASSED"}
                for case in CASES
            ]
            print(result.stdout, end="")
            if result.returncode or tuple(passed) != CASES:
                print(result.stderr[-6000:], file=sys.stderr)
                raise RuntimeError("installed Notes qualification failed")
            evidence = [
                json.loads(line.removeprefix("PDS54_RECEIPT="))
                for line in result.stdout.splitlines()
                if line.startswith("PDS54_RECEIPT=")
            ]
            if len(evidence) != 1 or evidence[0]["architecture"] != expected_arch:
                raise ValueError("installed runtime receipt mismatch")
            receipt["runtime"] = evidence[0]
            receipt["stage"] = "complete"
            receipt["status"] = "PASS"
    except Exception as error:
        receipt["failure_type"] = type(error).__name__
        print(f"PDS54_FAILED={type(error).__name__}", file=sys.stderr)
    finally:
        (output / "receipt.json").write_text(
            json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8",
        )
    return receipt


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--architecture", choices=("win-amd64", "win-arm64"),
                        required=True)
    args = parser.parse_args()
    receipt = qualify(args.output, args.architecture)
    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0 if receipt["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
