"""Opt-in real Windows console pilot; only a disposable synthetic workspace."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import sysconfig
import tempfile
from pathlib import Path

from scripts.issue21_disposable_selected_profiles import _disposable_environment
from scripts.issue21_native_attention_acceptance import _SETUP, _SETUP_MARKER
from scripts.issue27_installed_teacher_home_acceptance import (
    run_managed_bootstrap_acceptance,
)
from scripts.run_windows_pilot_smoke import (
    WindowsPilotSmokeError,
    _candidate_wheel,
    _download_release_artifacts,
    _powershell,
    _run,
    _sha256,
)


def run_physical_pilot(
    repo: Path, architecture: str, *, paper_only: bool = False,
) -> int:
    """Install the exact candidate, then launch the actual foreground console."""
    if (
        os.name != "nt"
        or sysconfig.get_platform().casefold() != architecture
        or (not paper_only and (not sys.stdin.isatty() or not sys.stdout.isatty()))
    ):
        print("PHYSICAL PILOT REFUSED: wrong interpreter or noninteractive console.")
        return 1

    with tempfile.TemporaryDirectory(prefix="pds27_physical_") as temporary:
        scratch = Path(temporary).resolve(strict=True)
        dist = scratch / "dist"
        target = scratch / "managed"
        case = scratch / "case"
        home = scratch / "home"
        components = scratch / "components"
        artifacts = scratch / "artifacts"
        for directory in (dist, case, home, components, artifacts):
            directory.mkdir()
        env = _disposable_environment(home)
        install_env = dict(env)
        install_env.pop("PIP_NO_INDEX", None)
        env["PDS_WORKSPACE_ROOT"] = str(case / "workspace")

        print("Building candidate wheel from the selected checkout.", flush=True)
        _run(
            (sys.executable, "-m", "build", "--wheel", "--outdir", str(dist)),
            cwd=repo, env=install_env,
        )
        wheel = _candidate_wheel(dist)
        digest = _sha256(wheel)
        print("Downloading and authenticating exact release artifacts.", flush=True)
        _download_release_artifacts(components, artifacts)
        print("Installing exact composition in temporary storage.", flush=True)
        _run(
            (
                shutil.which("pwsh.exe") or _powershell(),
                "-NoProfile", "-ExecutionPolicy", "Bypass",
                "-File", str(repo / "scripts" / "bootstrap_windows.ps1"),
                "-SuiteWheel", str(wheel), "-SuiteWheelSha256", digest,
                "-PythonExe", sys.executable, "-EnvironmentPath", str(target),
                "-ArtifactDirectory", str(artifacts),
                "-AllComponents", "-Apply", "-Yes",
            ),
            cwd=case, env=install_env,
            timeout=1200.0,
        )
        python = target / "Scripts" / "python.exe"
        pds = target / "Scripts" / "pds.exe"
        observed = _run(
            (
                str(python), "-I", "-c",
                "import sysconfig; print(sysconfig.get_platform().casefold())",
            ),
            cwd=case, env=env,
        ).stdout.strip()
        if observed != architecture:
            print("PHYSICAL PILOT REFUSED: managed interpreter mismatch.")
            return 1

        if paper_only:
            result = _run(
                (
                    str(python), "-E", "-s", "-B",
                    str(repo / "scripts/issue27_managed_returned_paper_rehearsal.py"),
                    "--wheelhouse", str(artifacts),
                ),
                cwd=case, env=env,
            )
            print(result.stdout.strip())
            if "PDS27_MANAGED_PAPER_HOME_PASSED" not in result.stdout:
                return 1
            print("PDS27_PAPER_CANDIDATE_WHEEL_SHA256=" + digest)
            print("PDS27_PAPER_AUTOMATED_ACCEPTANCE_PASSED")
            return 0

        status = run_managed_bootstrap_acceptance(target)
        print("Managed synthetic Attention acceptance:", status, flush=True)
        if status != "installed_teacher_journey_passed":
            return 1
        setup = _run(
            (str(python), "-I", "-B", "-c", _SETUP), cwd=case, env=env,
        )
        if setup.stdout.strip() != _SETUP_MARKER:
            print("PHYSICAL PILOT REFUSED: fictional fixture setup failed.")
            return 1

        # The child receives only the disposable environment. No parent process
        # variables are changed. Do not capture or pipe the real console.
        print(
            "PHYSICAL PILOT: synthetic class_a only. Follow the review checklist. "
            "Q exits the installed Suite.",
            flush=True,
        )
        console_result = subprocess.run(
            [str(pds)], cwd=case, env=env, check=False,
        )
        if console_result.returncode != 0:
            print("PHYSICAL PILOT FAILED: installed console returned nonzero.")
            return 1
        print("PDS27_PHYSICAL_CONSOLE_EXIT=0")
        print("PDS27_PHYSICAL_INTERPRETER=" + observed)
        print("PDS27_CANDIDATE_WHEEL_SHA256=" + digest)
        print("PDS27_HUMAN_REVIEW_REQUIRED")
        return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--architecture", choices=("win-amd64", "win-arm64"), required=True
    )
    parser.add_argument(
        "--paper-only", action="store_true",
        help="Run unattended digital paper qualification instead of the console.",
    )
    args = parser.parse_args(argv)
    try:
        return run_physical_pilot(
            Path(__file__).resolve().parents[1], args.architecture,
            paper_only=args.paper_only
        )
    except (OSError, WindowsPilotSmokeError) as error:
        # These commands use only candidate artifacts and fictional records.
        # Preserve the bounded command diagnostics for the maintainer.
        print(f"PHYSICAL PILOT FAILED: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
