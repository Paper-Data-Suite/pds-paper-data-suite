"""Suite #21 E3C2A: subprocess transport for fictional view frames only.

A child process, clean temporary cwd, Python -I and sanitized environment
reduce accidental context leakage; they DO NOT enforce Windows/OS sandboxing
or read-only filesystem rights. Real teacher data is never accepted.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Final

from paper_data_suite.module_attention_worker_protocol import (
    SyntheticView,
    WorkerObservation,
    decode_worker_response,
    encode_synthetic_view,
)

_TIMEOUT_SECONDS: Final = 5
_MAX_OUTPUT_BYTES: Final = 2048
_WORKER = (
    Path(__file__).resolve().parent.parent
    / "scripts"
    / "issue21_e3c2_synthetic_worker.py"
)


def _worker_environment(home: Path) -> dict[str, str]:
    """Only OS startup variables; do not inherit PDS or Python customizers."""
    os_keys = {"PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "COMSPEC", "LANG"}
    environment = {
        key: value for key, value in os.environ.items()
        if key.upper() in os_keys
    }
    environment.update(
        {
            "HOME": str(home),
            "USERPROFILE": str(home),
            "APPDATA": str(home),
            "LOCALAPPDATA": str(home),
            "TMP": str(home),
            "TEMP": str(home),
            "TMPDIR": str(home),
            "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PIP_NO_INDEX": "1",
        }
    )
    return environment


def run_synthetic_worker(view: SyntheticView) -> WorkerObservation:
    """Execute deterministic fiction-only wire processing, never producers."""
    frame = encode_synthetic_view(view)
    if frame is None:
        return WorkerObservation("invalid_request")
    try:
        if not _WORKER.is_file() or _WORKER.is_symlink():
            return WorkerObservation("worker_failed")
        executable = Path(sys.executable)
        if not executable.is_absolute() or not executable.is_file():
            return WorkerObservation("worker_failed")
        with tempfile.TemporaryDirectory(prefix="pds21_e3c2_synthetic_") as temp:
            root = Path(temp)
            home = root / "home"
            home.mkdir()
            completed = subprocess.run(
                [str(executable), "-I", "-S", "-B", str(_WORKER)],
                cwd=root,
                env=_worker_environment(home),
                input=frame,
                capture_output=True,
                check=False,
                timeout=_TIMEOUT_SECONDS,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            if (
                completed.returncode != 0
                or type(completed.stdout) is not bytes
                or len(completed.stdout) > _MAX_OUTPUT_BYTES
                or completed.stderr
            ):
                return WorkerObservation("worker_failed")
            return decode_worker_response(
                completed.stdout,
                expected_owner=view.owner,
                expected_items=view.items,
            )
    except subprocess.TimeoutExpired:
        return WorkerObservation("worker_timed_out")
    except (OSError, ValueError, RuntimeError):
        return WorkerObservation("worker_failed")
