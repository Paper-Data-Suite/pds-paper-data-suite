"""Issue #63: installed recency acceptance on Windows x64/ARM64."""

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
import subprocess
import sys
import sysconfig
from io import StringIO
from pathlib import Path

from pds_core import workspace
from paper_data_suite.compatibility import load_release_compatibility_manifest
from paper_data_suite.settings import load_suite_settings, suite_settings_path
from paper_data_suite.teacher_home import run_teacher_home

root = Path.cwd() / "synthetic-workspace"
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

assert versions["pds-meridian"] == "0.4.3"
assert versions["pds-core"] == "0.6.7"
assert not any(key.upper().startswith("PDS_") for key in os.environ)
assert not any(key.upper() == "PYTHONPATH" for key in os.environ)
profile = Path(os.environ["LOCALAPPDATA"]).resolve()
settings = suite_settings_path()
assert settings.resolve().is_relative_to(profile)
scripts = Path(sysconfig.get_path("scripts")).resolve()
pds = scripts / "pds.exe"
assert pds.is_file() and scripts.is_relative_to(prefix)

def start(name):
    print("PDS63_CASE_STARTED=" + name, flush=True)

def done(name):
    print("PDS63_CASE_PASSED=" + name, flush=True)

def command(*args, status=0, choices=""):
    result = subprocess.run(
        [str(pds), *args], input=choices, text=True,
        encoding="utf-8", errors="replace", capture_output=True,
        timeout=90, check=False,
    )
    if result.returncode != status:
        print(result.stdout[-6000:], file=sys.stderr)
        print(result.stderr[-6000:], file=sys.stderr)
        raise AssertionError((args, result.returncode, status))
    return result

def launched(component, *, marker):
    result = command("launch", component, choices="q\n")
    assert "recent component context was not saved" not in result.stderr, (
        result.stderr
    )
    assert marker in result.stdout, result.stdout[-6000:]
    return result

def history(expected):
    data = json.loads(settings.read_text(encoding="utf-8"))
    assert data == {
        "record_type": "paper_data_suite_settings",
        "schema_version": "1",
        "recent_components": list(expected),
    }
    assert load_suite_settings().recent_components == tuple(expected)

def snapshot(path):
    return {
        str(item.relative_to(path)):
        hashlib.sha256(item.read_bytes()).hexdigest() if item.is_file() else "dir"
        for item in path.rglob("*")
    }

class Terminal(StringIO):
    def isatty(self):
        return True

def refuse(*args, **kwargs):
    raise AssertionError("unexpected unrelated Suite action")

def home(choices, *, launch=refuse):
    terminal = Terminal(choices)
    out = Terminal()
    result = run_teacher_home(
        input_stream=terminal, output=out, launch=launch,
        doctor=refuse, show_help=refuse,
    )
    assert result == 0 and terminal.read() == ""
    return out.getvalue()

start("readonly_first_run")
assert not settings.exists()
assert not root.exists()
result = command("settings", "show")
assert "Recent components:\n  None" in result.stdout
assert not settings.exists() and not root.exists()
manifest = load_release_compatibility_manifest()
assert "meridian" not in {component.component_id for component in manifest.components}
done("readonly_first_run")

workspace.ensure_workspace_root(root)
workspace.save_workspace_root(root)
os.environ["PDS_WORKSPACE_ROOT"] = str(root)
assert workspace.resolve_workspace_root() == root.resolve()
sentinel = root / "synthetic-domain-sentinel.txt"
sentinel.write_bytes(b"fictional classroom evidence")
selection = workspace.load_workspace_config()

start("historical_application")
launched("quillan", marker="Quillan")
history(("quillan",))
done("historical_application")

start("meridian_launch")
launched("meridian", marker="Teacher Settings / First-Time Setup")
history(("meridian", "quillan"))
done("meridian_launch")

start("read_views")
before = settings.read_bytes()
before_root = snapshot(root)
show = command("settings", "show").stdout
assert "1. Meridian (available)" in show, show
assert "2. Quillan (available)" in show, show
view = home("11\nb\nq\n")
assert "Recent Applications" in view and "1. Meridian — available" in view, view
assert "2. Quillan — available" in view, view
assert settings.read_bytes() == before and snapshot(root) == before_root
assert workspace.load_workspace_config() == selection
# A separate installed interpreter can present status without importing owners.
probe = subprocess.run(
    [sys.executable, "-I", "-B", "-c",
     "import sys; from paper_data_suite.cli import main; "
     "assert main(('settings','show')) == 0; "
     "assert not any(n.split('.')[0] in "
     "{'scoreform','quillan','concord','meridian','vitrine','portia'} "
     "for n in sys.modules)"],
    capture_output=True, text=True, encoding="utf-8", errors="replace",
    timeout=90, check=False,
)
assert probe.returncode == 0, probe.stderr
done("read_views")

start("home_reopen")
# Drive only Suite choices in an injected terminal; the actual application
# launch still crosses the installed pds and Meridian console boundaries.
reopened = []
def open_recent(component):
    assert component == "meridian"
    launched(component, marker="Teacher Settings / First-Time Setup")
    reopened.append(component)
    return 0

view = home("11\n1\nq\n", launch=open_recent)
assert reopened == ["meridian"]
assert "Returned from Meridian." in view, view
history(("meridian", "quillan"))
done("home_reopen")

start("dedup")
launched("quillan", marker="Quillan")
history(("quillan", "meridian"))
launched("meridian", marker="Teacher Settings / First-Time Setup")
history(("meridian", "quillan"))
done("dedup")

start("refused_launch")
before = settings.read_bytes()
command("launch", "core", status=1)
command("launch", "synthetic-unknown", status=2)
assert settings.read_bytes() == before
done("refused_launch")

start("clear_recent")
before_root = snapshot(root)
command("settings", "clear-recent")
history(())
assert snapshot(root) == before_root
assert workspace.load_workspace_config() == selection
assert "Recent components:\n  None" in command("settings", "show").stdout
done("clear_recent")

start("reset_recent")
launched("meridian", marker="Teacher Settings / First-Time Setup")
history(("meridian",))
before_root = snapshot(root)
command("settings", "reset")
history(())
assert snapshot(root) == before_root
assert workspace.load_workspace_config() == selection
done("reset_recent")

start("invalid_settings")
data = json.loads(settings.read_text(encoding="utf-8"))
data["recent_components"] = ["meridian", "core"]
settings.write_text(json.dumps(data), encoding="utf-8")
before = settings.read_bytes()
before_root = snapshot(root)
command("settings", "show", status=1)
command("settings", "clear-recent", status=1)
assert settings.read_bytes() == before
view = home("11\nb\nq\n")
assert "Recent application settings could not be read" in view, view
assert settings.read_bytes() == before
command("settings", "reset")
history(())
assert snapshot(root) == before_root
assert workspace.load_workspace_config() == selection
assert sentinel.read_bytes() == b"fictional classroom evidence"
done("invalid_settings")

print("PDS63_RECEIPT=" + json.dumps({
    "architecture": sysconfig.get_platform(), "python": sys.version.split()[0],
    "versions": versions,
}), flush=True)
'''

CASES = (
    "readonly_first_run", "historical_application", "meridian_launch",
    "read_views", "home_reopen", "dedup", "refused_launch", "clear_recent",
    "reset_recent", "invalid_settings",
)


def qualify(
    output: Path,
    expected_arch: str,
    *,
    child_source: str = _CHILD,
    cases: tuple[str, ...] = CASES,
    marker_prefix: str = "PDS63",
) -> dict[str, Any]:
    """Provision the pinned composition and execute an explicit test scenario."""
    case_marker = f"{marker_prefix}_CASE_PASSED="
    receipt_marker = f"{marker_prefix}_RECEIPT="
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
        with tempfile.TemporaryDirectory(
            prefix=f"{marker_prefix.lower()}-", dir=output,
        ) as temp:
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
            receipt["tree"] = run(
                ["git", "rev-parse", "HEAD^{tree}"], cwd=REPO, env=network,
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
            pins = [
                dict(pin) for pin in read_contract()["candidate"]["distributions"]
            ]
            # Reproduce the official wheel named in the original defect.
            # Leave the #65 migration composition and compatibility manifest intact.
            meridian = [pin for pin in pins if pin["distribution"] == "pds-meridian"]
            if len(meridian) != 1:
                raise ValueError("expected exactly one Meridian pin")
            meridian[0].update(
                version="0.4.3",
                wheel="pds_meridian-0.4.3-py3-none-any.whl",
                sha256=(
                    "4ce73b90202e626f7772b77bdad7a63c1"
                    "ba1b27709d51d2bebb41b0aaf9f2fed"
                ),
            )
            receipt["component_wheel_sha256"] = {
                pin["distribution"]: pin["sha256"]
                for pin in pins if pin["role"] != "suite"
            }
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
            script.write_text(child_source, encoding="utf-8")
            pin_file = base / "pins.json"
            pin_file.write_text(json.dumps(pins), encoding="utf-8")
            result = subprocess.run(
                [str(python), "-I", "-B", str(script), str(pin_file)],
                cwd=base, env=offline, stdin=subprocess.DEVNULL,
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=600, check=False,
            )
            (output / "synthetic.log").write_text(
                result.stdout + "\n" + result.stderr, encoding="utf-8",
            )
            passed = [
                line.removeprefix(case_marker)
                for line in result.stdout.splitlines()
                if line.startswith(case_marker)
            ]
            receipt["cases"] = [
                {"case": case, "status": "PASS" if case in passed else "NOT_PASSED"}
                for case in cases
            ]
            print(result.stdout, end="")
            if result.returncode or tuple(passed) != cases:
                print(result.stderr[-6000:], file=sys.stderr)
                raise RuntimeError(f"{marker_prefix} installed qualification failed")
            evidence = [
                json.loads(line.removeprefix(receipt_marker))
                for line in result.stdout.splitlines()
                if line.startswith(receipt_marker)
            ]
            if len(evidence) != 1 or evidence[0]["architecture"] != expected_arch:
                raise ValueError("installed runtime receipt mismatch")
            receipt["runtime"] = evidence[0]
            receipt["stage"] = "complete"
            receipt["status"] = "PASS"
    except Exception as error:
        receipt["failure_type"] = type(error).__name__
        print(f"{marker_prefix}_FAILED={type(error).__name__}", file=sys.stderr)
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
