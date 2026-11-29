"""Suite's terminal screen clears on real consoles, not in logs or files."""

from __future__ import annotations

import os
from io import StringIO
from typing import cast

import pytest

from paper_data_suite import teacher_home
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
    monkeypatch.setattr(screen.os, "isatty", lambda fd: fd == 42)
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
    monkeypatch.setattr(screen.os, "isatty", lambda fd: fd == 42)
    monkeypatch.setattr(screen, "supports_teacher_ansi", lambda _: False)
    monkeypatch.setattr(
        screen.shutil, "get_terminal_size",
        lambda fallback: os.terminal_size((80, 28)),
    )
    assert screen.clear_teacher_screen(out)
    assert out.getvalue() == "\n" * 28
    assert "\x1b" not in out.getvalue()


def test_redirected_output_never_clears(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    out = Console(terminal=False)
    monkeypatch.setattr(screen.os, "isatty", lambda fd: fd == 42)
    monkeypatch.setattr(screen, "supports_teacher_ansi", lambda _: True)
    assert not screen.clear_teacher_screen(out)
    assert out.getvalue() == ""


def test_misleading_tty_fileno_without_real_console_never_clears(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    out = Console()
    monkeypatch.setattr(screen.os, "isatty", lambda fd: False)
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
