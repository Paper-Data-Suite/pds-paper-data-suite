"""Clear the ATTACHED Windows console even when stdout is a PowerShell pipe.

CONOUT$ identifies the process's attached console independently of redirected
stdout. Use only after an explicitly interactive Suite pilot opts into direct
console rendering. This function neither changes terminal modes nor shells out.
"""

from __future__ import annotations

import ctypes
import os
from ctypes import wintypes


class _Coord(ctypes.Structure):
    _fields_ = [("X", ctypes.c_short), ("Y", ctypes.c_short)]


class _Rect(ctypes.Structure):
    _fields_ = [
        ("Left", ctypes.c_short),
        ("Top", ctypes.c_short),
        ("Right", ctypes.c_short),
        ("Bottom", ctypes.c_short),
    ]


class _BufferInfo(ctypes.Structure):
    _fields_ = [
        ("dwSize", _Coord),
        ("dwCursorPosition", _Coord),
        ("wAttributes", ctypes.c_ushort),
        ("srWindow", _Rect),
        ("dwMaximumWindowSize", _Coord),
    ]


def clear_attached_windows_console() -> bool:
    """Win32 clear via CONOUT$, refusing absence of an attached console.

    Fill the console buffer and reset cursor, as the native Windows clear
    operation does. Works even if PowerShell captures Python's stdout in a
    pipe. Return False if no real attached console or Win32 call succeeds.
    """
    if os.name != "nt":
        return False
    handle: int | None = None
    close = None
    try:
        loader = getattr(ctypes, "WinDLL", None)
        if loader is None:
            return False
        kernel = loader("kernel32", use_last_error=True)

        create = kernel.CreateFileW
        create.argtypes = [
            wintypes.LPCWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.LPVOID,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.HANDLE,
        ]
        create.restype = wintypes.HANDLE
        handle = create(
            "CONOUT$",
            0xC0000000,  # GENERIC_READ | GENERIC_WRITE
            0x00000003,  # FILE_SHARE_READ | FILE_SHARE_WRITE
            None,
            3,  # OPEN_EXISTING
            0,
            None,
        )
        if handle is None or handle == ctypes.c_void_p(-1).value:
            return False

        close = kernel.CloseHandle
        close.argtypes = [wintypes.HANDLE]
        close.restype = wintypes.BOOL

        get_info = kernel.GetConsoleScreenBufferInfo
        get_info.argtypes = [wintypes.HANDLE, ctypes.POINTER(_BufferInfo)]
        get_info.restype = wintypes.BOOL
        info = _BufferInfo()
        if not get_info(handle, ctypes.byref(info)):
            return False
        width = int(info.dwSize.X)
        height = int(info.dwSize.Y)
        if not 1 <= width <= 1000 or not 1 <= height <= 32767:
            return False
        cells = width * height
        origin = _Coord(0, 0)

        fill_chars = kernel.FillConsoleOutputCharacterW
        fill_chars.argtypes = [
            wintypes.HANDLE,
            wintypes.WCHAR,
            wintypes.DWORD,
            _Coord,
            ctypes.POINTER(wintypes.DWORD),
        ]
        fill_chars.restype = wintypes.BOOL

        fill_attr = kernel.FillConsoleOutputAttribute
        fill_attr.argtypes = [
            wintypes.HANDLE,
            wintypes.WORD,
            wintypes.DWORD,
            _Coord,
            ctypes.POINTER(wintypes.DWORD),
        ]
        fill_attr.restype = wintypes.BOOL

        move = kernel.SetConsoleCursorPosition
        move.argtypes = [wintypes.HANDLE, _Coord]
        move.restype = wintypes.BOOL

        chars_written = wintypes.DWORD(0)
        attr_written = wintypes.DWORD(0)
        return bool(
            fill_chars(
                handle, " ", cells, origin, ctypes.byref(chars_written)
            )
            and chars_written.value == cells
            and fill_attr(
                handle, info.wAttributes, cells, origin,
                ctypes.byref(attr_written),
            )
            and attr_written.value == cells
            and move(handle, origin)
        )
    except (AttributeError, OSError, ValueError, TypeError):
        return False
    finally:
        if handle is not None and handle != ctypes.c_void_p(-1).value:
            if close is not None:
                try:
                    close(handle)
                except (OSError, ValueError, TypeError):
                    pass
