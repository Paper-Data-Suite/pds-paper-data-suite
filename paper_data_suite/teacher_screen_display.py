"""Suite-owned terminal screen lifecycle for teacher-facing menus.

Core's teacher header renders text only; it intentionally never clears.
Suite clears *before* each teacher-facing screen on real terminals, while
preserving redirected output and test transcripts. No shell commands run.
"""

from __future__ import annotations

import os
import shutil
from typing import TextIO

from pds_core._teacher_terminal import supports_teacher_ansi


def clear_teacher_screen(output: TextIO) -> bool:
    """Clear a real console; never emit escapes into redirected output.

    Where VT is unavailable, scroll old contents off-screen with blank
    lines. This is a conservative display fallback, not a terminal reset.
    """
    try:
        if not output.isatty() or not os.isatty(output.fileno()):
            return False
        if supports_teacher_ansi(output):
            output.write("\x1b[2J\x1b[H")
        else:
            height = shutil.get_terminal_size(fallback=(80, 25)).lines
            output.write("\n" * min(max(height, 24), 80))
        output.flush()
        return True
    except (AttributeError, OSError, ValueError, TypeError):
        return False
