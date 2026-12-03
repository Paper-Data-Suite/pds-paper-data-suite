"""Suite's terminal screen clears on real consoles, not in logs or files."""

from __future__ import annotations

import os
import shutil
from io import StringIO
from types import SimpleNamespace

import pytest

from paper_data_suite import teacher_home, windows_console_clear
from paper_data_suite import teacher_screen_display as screen
from paper_data_suite.teacher_experience_contracts import (
    CoreTeacherContractObservation,
)


class Console(StringIO):
    def __init__(self, *, terminal: bool = True) -> None:
        super().__init__()
        self.terminal = terminal

    def fileno(self) -> int:
        return 42

    def isatty(self) -> bool:
        return self.terminal


def test_enabled_terminal_vt_clears_with_ansi_before_header(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    out = Console()
    monkeypatch.setattr(os, "isatty", lambda fd: fd == 42)
    monkeypatch.setattr(screen, "supports_teacher_ansi", lambda _: True)
    header = teacher_home._Header(
        probe=lambda: CoreTeacherContractObservation(
            False, frozenset(), False, False
        ),
        importer=lambda _: None,
    )
    header.print("Teacher Home", output=out)
    assert out.getvalue() == "\x1b[2J\x1b[HPaper Data Suite\nTeacher Home\n"


def test_terminal_without_vt_gets_safe_scroll_clear(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    out = Console()
    monkeypatch.setattr(os, "isatty", lambda fd: fd == 42)
    monkeypatch.setattr(screen, "supports_teacher_ansi", lambda _: False)
    monkeypatch.setattr(
        shutil, "get_terminal_size",
        lambda fallback: os.terminal_size((80, 28)),
    )
    assert screen.clear_teacher_screen(out)
    assert out.getvalue() == "\n" * 28
    assert "\x1b" not in out.getvalue()


def test_redirected_output_never_clears(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    out = Console(terminal=False)
    monkeypatch.setattr(os, "isatty", lambda fd: fd == 42)
    monkeypatch.setattr(screen, "supports_teacher_ansi", lambda _: True)
    assert not screen.clear_teacher_screen(out)
    assert out.getvalue() == ""


def test_misleading_tty_fileno_without_real_console_never_clears(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    out = Console()
    monkeypatch.setattr(os, "isatty", lambda fd: False)
    monkeypatch.setattr(screen, "supports_teacher_ansi", lambda _: True)
    assert not screen.clear_teacher_screen(out)
    assert out.getvalue() == ""


def test_stringio_test_transcript_never_clears() -> None:
    transcript = StringIO()
    assert not screen.clear_teacher_screen(transcript)
    assert transcript.getvalue() == ""


def test_header_reprints_only_after_screen_clearing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    out = Console()
    attempts: list[str] = []

    def fake_clear(output: object) -> bool:
        attempts.append("clear")
        return True

    monkeypatch.setattr(teacher_home, "clear_teacher_screen", fake_clear)
    header = teacher_home._Header(
        probe=lambda: CoreTeacherContractObservation(
            False, frozenset(), False, False
        ),
        importer=lambda _: None,
    )
    header.print("Teacher Home", output=out)
    header.print("Attention Needed", output=out)
    assert attempts == ["clear", "clear"]
    assert out.getvalue().count("Paper Data Suite") == 2


def test_opted_in_powershell_pipe_clears_attached_console(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """PowerShell can pipe Python stdout even while the user has a console."""
    piped = Console(terminal=False)
    attempts: list[str] = []

    def clear_direct() -> bool:
        attempts.append("attached_console")
        return True

    monkeypatch.setattr(screen, "sys", SimpleNamespace(stdout=piped))
    monkeypatch.setattr(screen, "_is_windows", lambda: True)
    monkeypatch.setattr(
        windows_console_clear,
        "clear_attached_windows_console",
        clear_direct,
    )
    monkeypatch.setenv("PDS_TEACHER_DIRECT_CONSOLE_CLEAR", "1")
    assert screen.clear_teacher_screen(piped)
    assert attempts == ["attached_console"]
    assert piped.getvalue() == ""


def test_redirected_console_requires_explicit_pilot_opt_in(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    piped = Console(terminal=False)
    monkeypatch.setattr(screen, "sys", SimpleNamespace(stdout=piped))
    monkeypatch.setattr(screen, "_is_windows", lambda: True)
    monkeypatch.delenv("PDS_TEACHER_DIRECT_CONSOLE_CLEAR", raising=False)

    def forbidden() -> bool:
        raise AssertionError("No direct console write without opt-in")

    monkeypatch.setattr(
        windows_console_clear, "clear_attached_windows_console",
        forbidden,
    )
    assert not screen.clear_teacher_screen(piped)
    assert piped.getvalue() == ""


def test_direct_clear_does_not_target_arbitrary_redirected_stream(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    active = Console(terminal=False)
    redirected = Console(terminal=False)
    monkeypatch.setattr(screen, "sys", SimpleNamespace(stdout=active))
    monkeypatch.setattr(screen, "_is_windows", lambda: True)
    monkeypatch.setenv("PDS_TEACHER_DIRECT_CONSOLE_CLEAR", "1")

    def forbidden() -> bool:
        raise AssertionError("Only selected stdout may clear attached console")

    monkeypatch.setattr(
        windows_console_clear, "clear_attached_windows_console",
        forbidden,
    )
    assert not screen.clear_teacher_screen(redirected)
    assert redirected.getvalue() == ""


def test_unavailable_attached_console_refuses_without_ansi_leak(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    piped = Console(terminal=False)
    monkeypatch.setattr(screen, "sys", SimpleNamespace(stdout=piped))
    monkeypatch.setattr(screen, "_is_windows", lambda: True)
    monkeypatch.setenv("PDS_TEACHER_DIRECT_CONSOLE_CLEAR", "1")
    monkeypatch.setattr(
        windows_console_clear,
        "clear_attached_windows_console",
        lambda: False,
    )
    assert not screen.clear_teacher_screen(piped)
    assert piped.getvalue() == ""


@pytest.mark.parametrize("no_color", [False, True])
def test_real_windows_stdout_clears_natively_by_default(
    monkeypatch: pytest.MonkeyPatch, no_color: bool,
) -> None:
    out = Console()
    calls: list[str] = []
    monkeypatch.setattr(screen, "sys", SimpleNamespace(stdout=out))
    monkeypatch.setattr(screen, "_is_windows", lambda: True)
    monkeypatch.setattr(os, "isatty", lambda fd: fd == 42)
    monkeypatch.delenv("PDS_TEACHER_DIRECT_CONSOLE_CLEAR", raising=False)
    if no_color:
        monkeypatch.setenv("NO_COLOR", "1")
    else:
        monkeypatch.delenv("NO_COLOR", raising=False)

    def native_clear() -> bool:
        calls.append("native")
        return True

    def forbidden(_: object) -> bool:
        raise AssertionError("Native clear should not need ANSI or blank lines")

    monkeypatch.setattr(
        windows_console_clear, "clear_attached_windows_console", native_clear,
    )
    monkeypatch.setattr(screen, "supports_teacher_ansi", forbidden)
    assert screen.clear_teacher_screen(out)
    assert calls == ["native"]
    assert out.getvalue() == ""


def test_real_windows_stdout_falls_back_to_vt_if_native_clear_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    out = Console()
    monkeypatch.setattr(screen, "sys", SimpleNamespace(stdout=out))
    monkeypatch.setattr(screen, "_is_windows", lambda: True)
    monkeypatch.setattr(os, "isatty", lambda fd: fd == 42)
    monkeypatch.delenv("PDS_TEACHER_DIRECT_CONSOLE_CLEAR", raising=False)
    monkeypatch.setattr(
        windows_console_clear, "clear_attached_windows_console", lambda: False,
    )
    monkeypatch.setattr(screen, "supports_teacher_ansi", lambda _: True)
    assert screen.clear_teacher_screen(out)
    assert out.getvalue() == "\x1b[2J\x1b[H"
