# Phase 0 Research: ScrcpySecureOverlay v2.0

## Decision 1: GUI Framework — PySide6 Primary
- **Decision**: Use `PySide6` as the primary Qt6 binding (with clean abstraction in `ui/`).
- **Rationale**: PySide6 is LGPL-licensed, officially maintained by Qt, has built-in Per-Monitor DPI Awareness v2 support on Windows, and avoids the dual-import `PyQt5` / `PySide6` boilerplate bugs seen in v1 (such as duplicate `QMenu`, `QCheckBox` imports in `OldTool/qtscrcpy_overlay.py`).
- **Alternatives Considered**: `PyQt5` (older Qt5, GPL/commercial licensing), `tkinter` (weak translucent/layered window support).

## Decision 2: XML Retrieval — In-Memory First (`uiautomator2` / `adb exec-out`)
- **Decision**: Retrieve XML hierarchy directly into memory via `uiautomator2` `dump_hierarchy()` when connected, falling back to `adb -s <serial> exec-out uiautomator dump /dev/tty` instead of `adb shell uiautomator dump /sdcard/temp.xml` + `adb pull`.
- **Rationale**: Eliminates SD card temporary files, reduces ADB roundtrips from 2–3 subprocesses to 1 stream, and satisfies Constitution Principle II.
- **Alternatives Considered**: Writing `/sdcard/window_dump_temp.xml` and pulling (v1 approach—leaves garbage files and is slower).

## Decision 3: XML Parsing & Selector Generation — Tree DOM (`xml.etree.ElementTree` with `UiNode` tree)
- **Decision**: Parse XML into a parent-linked `UiNode` tree before applying filters, preserving `sibling_index` among same-class/same-tag siblings.
- **Rationale**: v1 flattened all nodes into `list[dict]` immediately, losing hierarchy and producing ambiguous XPaths. Keeping the `UiNode` tree enables exact XPath (`//class[@resource-id="..."][idx]`), accurate overlapping-element parent/child inspection, and fast subtree filtering.
- **Alternatives Considered**: `lxml` (adds C-extension build dependency on some setups; stdlib `xml.etree.ElementTree` is fast enough for 50–500 node Android trees).

## Decision 4: Windows Tracking & HiDPI — Event-Driven + Geometry-Change Guard
- **Decision**: Combine Win32 `ctypes.windll.user32` (`EnumWindows`, `GetClientRect`, `ClientToScreen`, `IsIconic`, `IsWindowVisible`, `GetDpiForWindow`) with a lightweight event/timer hybrid that **only** updates Qt geometry when `(x, y, w, h, visible)` actually changes, and never calls `adjustSize()` inside the sync loop.
- **Rationale**: Fixes v1's 20Hz layout oscillation jitter and `UpdateLayeredWindowIndirect` GDI errors (by removing `QGraphicsDropShadowEffect` on `WA_TranslucentBackground` windows).
- **Alternatives Considered**: Pure 50ms unconditional `setGeometry` + `adjustSize()` (v1 bug).

## Decision 5: Configuration & Portable Storage
- **Decision**: Resolve config directory via `%APPDATA%\ScrcpySecureOverlay` by default, with an optional `--portable` flag or `SCRCPY_OVERLAY_HOME` env var to store `macros.json` and `recorder_settings.json` locally. Remove all hardcoded author paths (`C:\Super App\...`).
- **Rationale**: Clean separation of code and user data; works across any Windows machine.
