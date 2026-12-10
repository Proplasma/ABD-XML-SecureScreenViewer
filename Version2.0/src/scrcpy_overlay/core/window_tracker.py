"""Windows-native QtScrcpy/Scrcpy window discovery and HiDPI-aware geometry tracking."""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes
from dataclasses import dataclass
from typing import Optional

_EXCLUDED_PROCESS_NAMES = frozenset(
    {
        "chrome.exe",
        "msedge.exe",
        "thorium.exe",
        "firefox.exe",
        "brave.exe",
        "opera.exe",
        "explorer.exe",
        "code.exe",
        "windowsterminal.exe",
    }
)


@dataclass(frozen=True)
class WindowGeometry:
    """Logical screen geometry of a target window's client area."""

    hwnd: int
    title: str
    x: int
    y: int
    width: int
    height: int
    visible: bool
    minimized: bool
    dpi: int = 96


def enable_per_monitor_dpi_awareness() -> None:
    """Enable Windows Per-Monitor DPI Awareness v2 if supported."""
    if not sys.platform.startswith("win"):
        return
    try:
        # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4
        ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except Exception:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            pass


def _get_process_name(hwnd: int) -> str:
    if not sys.platform.startswith("win"):
        return ""
    pid = wintypes.DWORD()
    ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if not pid.value:
        return ""
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    handle = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
    if not handle:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(260)
        size = wintypes.DWORD(260)
        if ctypes.windll.kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
            return buf.value.rsplit("\\", 1)[-1].lower()
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)
    return ""


def find_target_windows(
    title_keyword: str = "Phone-",
    serial: Optional[str] = None,
) -> list[tuple[int, str]]:
    """Find all visible QtScrcpy/Mock windows matching Phone-<serial> or keyword."""
    if not sys.platform.startswith("win"):
        return []

    user32 = ctypes.windll.user32
    matches: list[tuple[int, str]] = []

    EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def callback(hwnd: int, _lparam: int) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return True
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        title = buf.value.strip()
        if not title:
            return True

        if serial and f"Phone-{serial}" in title:
            matches.insert(0, (hwnd, title))
            return True

        if title_keyword.lower() in title.lower() or "qtscrcpy" in title.lower() or "mock qtscrcpy" in title.lower():
            proc = _get_process_name(hwnd)
            if proc not in _EXCLUDED_PROCESS_NAMES:
                matches.append((hwnd, title))
        return True

    user32.EnumWindows(EnumWindowsProc(callback), 0)
    return matches


def get_window_geometry(hwnd: int, qt_dpr: float = 1.0) -> Optional[WindowGeometry]:
    """Read client-area geometry converted to Qt logical pixels using window DPI."""
    if not sys.platform.startswith("win") or not hwnd:
        return None

    user32 = ctypes.windll.user32
    if not user32.IsWindow(hwnd):
        return None

    visible = bool(user32.IsWindowVisible(hwnd))
    minimized = bool(user32.IsIconic(hwnd))

    length = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(max(1, length + 1))
    user32.GetWindowTextW(hwnd, buf, length + 1)
    title = buf.value.strip()

    rect = wintypes.RECT()
    if not user32.GetClientRect(hwnd, ctypes.byref(rect)):
        return None

    pt = wintypes.POINT(rect.left, rect.top)
    if not user32.ClientToScreen(hwnd, ctypes.byref(pt)):
        return None

    dpi = 96
    try:
        dpi = int(user32.GetDpiForWindow(hwnd)) or 96
    except Exception:
        pass

    scale = qt_dpr if qt_dpr > 0 else (dpi / 96.0)
    phys_w = rect.right - rect.left
    phys_h = rect.bottom - rect.top
    if phys_w <= 0 or phys_h <= 0:
        return WindowGeometry(
            hwnd=hwnd,
            title=title,
            x=round(pt.x / scale),
            y=round(pt.y / scale),
            width=0,
            height=0,
            visible=visible,
            minimized=minimized,
            dpi=dpi,
        )

    return WindowGeometry(
        hwnd=hwnd,
        title=title,
        x=round(pt.x / scale),
        y=round(pt.y / scale),
        width=round(phys_w / scale),
        height=round(phys_h / scale),
        visible=visible,
        minimized=minimized,
        dpi=dpi,
    )
