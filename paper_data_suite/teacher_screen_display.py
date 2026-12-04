"""Suite-owned terminal screen lifecycle for teacher-facing menus.

Core's teacher header renders text only; it intentionally never clears.
Suite clears *before* each teacher-facing screen on real terminals, while
preserving redirected output and test transcripts. No shell commands run.
"""

from __future__ import annotations

import os
import shutil
import sys
from typing import TextIO

from paper_data_suite import windows_console_clear


def _is_windows() -> bool:
    return os.name == "nt"


def supports_teacher_ansi(output: TextIO) -> bool:
    """Conservative Suite-owned ANSI probe; no dependency on private Core APIs.

    Never modify console mode, including in older supported Core 0.6.3.
    Windows without confirmed VT support can still use the native console clear.
    """
    if os.environ.get("NO_COLOR"):
        return False
    term = os.environ.get("TERM", "").strip()
    if term.casefold() == "dumb":
        return False
    try:
        if not output.isatty():
            return False
        if not _is_windows():
            return bool(term)
        import ctypes
        import msvcrt

        get_osfhandle = getattr(msvcrt, "get_osfhandle", None)
        loader = getattr(ctypes, "WinDLL", None)
        if get_osfhandle is None or loader is None:
            return False
        handle = get_osfhandle(output.fileno())
        if handle == -1:
            return False
        kernel = loader("kernel32", use_last_error=True)
        get_mode = kernel.GetConsoleMode
        get_mode.argtypes = [
            ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32),
        ]
        get_mode.restype = ctypes.c_int
        mode = ctypes.c_uint32(0)
        if not get_mode(ctypes.c_void_p(handle), ctypes.byref(mode)):
            return False
        return bool(mode.value & 0x0004)
    except (AttributeError, OSError, ValueError, TypeError, ImportError):
        return False


def clear_teacher_screen(output: TextIO) -> bool:
    """Clear an actual teacher console, not an arbitrary log/test stream.

    Prefer the native attached-console clear on real Windows stdout.
    Explicitly interactive legacy pilots may opt in when PowerShell pipes
    stdout; ordinary redirected output never clears the attached console.
    """
    try:
        if (
            output is sys.stdout
            and _is_windows()
            and os.environ.get("PDS_TEACHER_DIRECT_CONSOLE_CLEAR") == "1"
        ):
            output.flush()
            if windows_console_clear.clear_attached_windows_console():
                return True
        if not output.isatty() or not os.isatty(output.fileno()):
            return False
        # Real Windows console output must clear even without VT support,
        # without color, or without the legacy pilot environment flag.
        if output is sys.stdout and _is_windows():
            output.flush()
            if windows_console_clear.clear_attached_windows_console():
                return True
        if supports_teacher_ansi(output):
            output.write("\x1b[2J\x1b[H")
        else:
            height = shutil.get_terminal_size(fallback=(80, 25)).lines
            output.write("\n" * min(max(height, 24), 80))
        output.flush()
        return True
    except (AttributeError, OSError, ValueError, TypeError):
        return False
