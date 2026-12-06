"""Issue #53: finite installed Suite/Core acceptance on Windows x64/ARM64."""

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
from pds_core.classes import load_class_roster, write_class_roster
from pds_core.rosters import create_roster, write_roster
from pds_core.school_years import get_active_school_year
from pds_core.standards import (
    StandardDefinition, StandardsLibrary, StandardsProfile,
    load_standards_library, standards_library_path, write_standards_library,
)
from paper_data_suite import cli
from paper_data_suite.teacher_home import run_teacher_home

root = Path.cwd() / "synthetic-workspace"
alternate = Path.cwd() / "alternate-workspace"
year = "2026-2027"
at = "2026-09-01T00:00:00+00:00"
class_id = "synthetic_class"
one, two, profile = "synthetic:one", "synthetic:two", "synthetic_profile"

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

def refuse(*args, **kwargs):
    raise AssertionError("unexpected unrelated Suite action")

class Terminal(StringIO):
    def __init__(self, text="", before_confirm=None):
        super().__init__(text)
        self.before_confirm = before_confirm

    def isatty(self):
        return True

    def readline(self, *args):
        value = super().readline(*args)
        if value.strip() == "C" and self.before_confirm is not None:
            callback, self.before_confirm = self.before_confirm, None
            callback()
        return value

def visit(name, choices, *, expected=None, before_confirm=None):
    print("PDS53_CASE_STARTED=" + name, flush=True)
    terminal = Terminal("\n".join(choices) + "\n", before_confirm)
    output = Terminal()
    try:
        result = run_teacher_home(
            input_stream=terminal, output=output,
            launch=refuse, doctor=refuse, show_help=refuse,
            recent=refuse,
        )
        text = output.getvalue()
        assert result == 0, "Suite exit"
        assert "Workspace & Classroom Management — available" in text
        assert "Leaving Paper Data Suite." in text
        assert terminal.read() == "", "unconsumed input"
        if expected:
            assert expected in text, expected
        assert "Changes may have been made" not in text
    except BaseException:
        # All output belongs to a fictional fixture, not a classroom.
        print(output.getvalue()[-16000:], file=sys.stderr)
        raise
    return text

def completed(name):
    print("PDS53_CASE_PASSED=" + name, flush=True)

def digest():
    return {
        str(path.relative_to(root)):
            hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "dir"
        for path in root.rglob("*")
    }

def row(student_id, period="2"):
    return dict(student_id=student_id, first_name="Ari", last_name="Example",
                period=period, note="fictional")

# The parent process strips all inherited PDS variables and isolates profiles.
assert not any(k.upper().startswith("PDS_") for k in os.environ)
workspace.ensure_workspace_root(root)
workspace.save_workspace_root(root)
os.environ["PDS_WORKSPACE_ROOT"] = str(root)

text = visit("preference", ["7", "4", "1", str(alternate), "C", "", "q"],
             expected="Affected Core scopes: workspace")
assert "Durability: committed" in text
assert "environment override" in text
assert workspace.load_workspace_config().workspace_root == alternate.resolve()
assert workspace.resolve_workspace_root() == root.resolve()
del os.environ["PDS_WORKSPACE_ROOT"]
assert workspace.resolve_workspace_root() == alternate.resolve()
os.environ["PDS_WORKSPACE_ROOT"] = str(root)
completed("preference")

text = visit("school_year", ["7", "5", "1", year, at, "C", "", "q"],
             expected="Affected Core scopes: school_year")
assert "Durability: committed" in text
assert get_active_school_year(root) == year
completed("school_year")

text = visit("class_create", ["7", "6", class_id, at, "C", "", "q"],
             expected="Affected Core scopes: class")
assert "Durability: committed" in text
completed("class_create")

csv = Path.cwd() / "candidate.csv"
write_roster(csv, create_roster(class_id, [row("0007"), row("0011")]))
text = visit("roster_import", ["7", "2", "1", "I", str(csv), "C", "", "q"],
             expected="Affected Core scopes: roster")
assert "Durability: committed" in text
roster = load_class_roster(root, class_id)
assert [s.student_id for s in roster.students] == ["0007", "0011"]
from pds_core.routes import class_dir
historical = class_dir(root, class_id) / "synthetic-producer-work.txt"
historical.write_bytes(b"preserve fictional historical evidence")
completed("roster_import")

library = StandardsLibrary(
    standards=(
        StandardDefinition(one, "ONE", "Synthetic", "One", "First standard"),
        StandardDefinition(two, "TWO", "Synthetic", "Two", "Second standard"),
    ),
    profiles=(StandardsProfile(profile, (one,), title="Synthetic profile"),),
)
standards_path = standards_library_path(root)
write_standards_library(standards_path, library)

before = digest()
text = visit("browse_cancel",
             ["7", "1", "B", "2", "1", "2", "E", "period", "3", "DONE",
              "B", "B", "B", "B", "B", "3", "1", "B", "2", "B", "B", "B",
              "q"])
assert "ID: 0011" in text and "PREVIEW ONLY" in text
assert digest() == before
completed("browse_cancel")

text = visit("roster_edit",
             ["7", "2", "1", "2", "E", "period", "3", "DONE", "C", "", "q"],
             expected="Affected Core scopes: roster")
assert "Durability: committed" in text
roster = load_class_roster(root, class_id)
assert roster.students[0].period == "2" and roster.students[1].period == "3"
assert roster.students[1].extra_fields["note"] == "fictional"
completed("roster_edit")

def external_edit():
    write_class_roster(root, create_roster(class_id, [row("0007"), row("0011", "4")]),
                       overwrite=True)

text = visit("stale_preview",
             ["7", "2", "1", "2", "E", "period", "5", "DONE", "C", "", "q"],
             expected="Durability: no change", before_confirm=external_edit)
assert load_class_roster(root, class_id).students[1].period == "4"
completed("stale_preview")

text = visit("roster_remove", ["7", "2", "1", "2", "R", "C", "", "q"],
             expected="Affected Core scopes: roster")
assert "Durability: committed" in text
assert [s.student_id for s in load_class_roster(root, class_id).students] == ["0007"]
assert historical.read_bytes() == b"preserve fictional historical evidence"
completed("roster_remove")

text = visit("standards", ["7", "3", "3", "1", profile, two, "C", "", "q"],
             expected="Affected Core scopes: standards")
assert "Durability: committed" in text
assert load_standards_library(standards_path).profiles[0].standards == (one, two)
completed("standards")

before = digest()
text = visit("navigation", ["7", "M", "7", "Q"])
assert digest() == before
completed("navigation")

print("PDS53_CASE_STARTED=cli_entry", flush=True)
# Exercise the actual no-argument CLI's interactive dispatch and redirected help.
# Only Q is supplied; unrelated launch paths are never selected.
previous_in, previous_out = sys.stdin, sys.stdout
try:
    sys.stdin, sys.stdout = Terminal("q\n"), Terminal()
    assert cli.main(()) == 0
    assert "Teacher Home" in sys.stdout.getvalue()
    sys.stdin, sys.stdout = StringIO(""), StringIO()
    assert cli.main(()) == 0
    assert "usage: pds" in sys.stdout.getvalue()
finally:
    sys.stdin, sys.stdout = previous_in, previous_out
assert digest() == before
completed("cli_entry")
print("PDS53_RECEIPT=" + json.dumps({
    "architecture": sysconfig.get_platform(), "python": sys.version.split()[0],
    "versions": versions,
}), flush=True)
'''

CASES = (
    "preference", "school_year", "class_create", "roster_import",
    "browse_cancel", "roster_edit", "stale_preview", "roster_remove",
    "standards", "navigation", "cli_entry",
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
        with tempfile.TemporaryDirectory(prefix="pds53-", dir=output) as temp:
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
                line.removeprefix("PDS53_CASE_PASSED=")
                for line in result.stdout.splitlines()
                if line.startswith("PDS53_CASE_PASSED=")
            ]
            receipt["cases"] = [
                {"case": case, "status": "PASS" if case in passed else "NOT_PASSED"}
                for case in CASES
            ]
            print(result.stdout, end="")
            if result.returncode or tuple(passed) != CASES:
                print(result.stderr[-6000:], file=sys.stderr)
                raise RuntimeError("installed classroom qualification failed")
            evidence = [
                json.loads(line.removeprefix("PDS53_RECEIPT="))
                for line in result.stdout.splitlines()
                if line.startswith("PDS53_RECEIPT=")
            ]
            if len(evidence) != 1 or evidence[0]["architecture"] != expected_arch:
                raise ValueError("installed runtime receipt mismatch")
            receipt["runtime"] = evidence[0]
            receipt["stage"] = "complete"
            receipt["status"] = "PASS"
    except Exception as error:
        receipt["failure_type"] = type(error).__name__
        print(f"PDS53_FAILED={type(error).__name__}", file=sys.stderr)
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
