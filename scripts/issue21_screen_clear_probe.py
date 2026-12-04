"""Windows screen-clear probe: no workspace, packages or teacher records.

Run from PowerShell in the Suite repository using the Suite .venv Python:
    & .\.venv\Scripts\python.exe -m scripts.issue21_screen_clear_probe
"""

from __future__ import annotations

import os
import sys

from paper_data_suite.teacher_screen_display import clear_teacher_screen


def main() -> int:
    if os.name != "nt":
        print("PDS21_SCREEN_PROBE unsupported_non_windows")
        return 2
    print("PDS21_SCREEN_PROBE BEFORE: this text should disappear.", flush=True)
    try:
        input("Press Enter to test the actual attached console: ")
    except (EOFError, KeyboardInterrupt):
        print("PDS21_SCREEN_PROBE cancelled")
        return 2
    # Test the ordinary Suite screen policy, without the legacy pilot opt-in.
    # This requires no Core wheel or teacher workspace.
    os.environ.pop("PDS_TEACHER_DIRECT_CONSOLE_CLEAR", None)
    cleared = clear_teacher_screen(sys.stdout)
    if not cleared:
        print("PDS21_SCREEN_PROBE unavailable_attached_console")
        return 2
    print(
        "PDS21_SCREEN_PROBE AFTER: only this screen should be visible.",
        flush=True,
    )
    print("If BEFORE remains visible, report: VISUAL CLEAR FAILED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
