# Implementation Plan: ScrcpySecureOverlay v2.0

**Branch**: `001-scrcpy-secure-overlay-v2` | **Date**: 2026-12-11 | **Spec**: [spec.md](file:///d:/Super-Tool/ADB-XML/Version2.0/specs/001-scrcpy-secure-overlay-v2/spec.md)

**Input**: Feature specification from `/specs/001-scrcpy-secure-overlay-v2/spec.md`

## Summary

Rewrite `OldTool/qtscrcpy_overlay.py` (4,585-line monolith) into a modular, well-tested Python 3.11+ / PySide6 desktop application under `Version2.0/`. Separate pure core domain logic (`adb`, `xml_parser`, `coordinates`, `window_tracker`, `macro`, `flow_diff`, `config`) from Qt6 UI components (`overlay`, `dock`, `dialogs`, `workers`), eliminating temp-file `/sdcard/` dumps, flat-DOM XPath bugs, 50ms layout jitter, layered-window GDI errors, and hardcoded paths.

## Technical Context

**Language/Version**: Python 3.11+ (verified `Python 3.11.9`)  
**Primary Dependencies**: `PySide6` (verified `6.11.1`), `uiautomator2` (installed), `ctypes` Win32 APIs  
**Storage**: JSON files (`macros.json`, `recorder_settings.json`, `flow_map.json`) in `%APPDATA%\ScrcpySecureOverlay` (or `--portable` local dir)  
**Testing**: `pytest` (unit tests for all `core/` modules without live Android device)  
**Target Platform**: Windows 10/11 (x64) with Per-Monitor DPI Awareness  
**Project Type**: Desktop application (`src/scrcpy_overlay/` + `tests/`)  
**Performance Goals**: Zero layout-oscillation jitter; <100ms geometry sync on window move/resize; <5ms XML DOM parse & filter  
**Constraints**: Zero `/sdcard/` temp files for XML dumps; strict `-s <serial>` ADB isolation; no hardcoded personal paths  
**Scale/Scope**: Full feature parity with v1 + structural fixes across ~15 focused modules

## Constitution Check

- **I. Modular Architecture**: PASS — `src/scrcpy_overlay/core/` vs `src/scrcpy_overlay/ui/`, single entrypoint `python -m scrcpy_overlay`.
- **II. Device Isolation & Zero-Temp ADB I/O**: PASS — `normalize_adb_command` enforces `-s <serial>`; `dump_xml_in_memory` uses `u2` or `adb exec-out`.
- **III. Test-First & Deterministic Core**: PASS — Every `core/` module has dedicated `pytest` unit tests.
- **IV. Windows-Native Precision & HiDPI Safety**: PASS — Geometry-change guard, no `adjustSize()` in tick loop, no `QGraphicsDropShadowEffect` on `WA_TranslucentBackground`.
- **V. Clean Configuration, Security & Observability**: PASS — `%APPDATA%` / `--portable`, `mask_sensitive_xml`, structured logging.

## Project Structure

### Documentation (this feature)

```text
specs/001-scrcpy-secure-overlay-v2/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── core-interfaces.md
└── tasks.md
```

### Source Code (repository root)

```text
Version2.0/
├── pyproject.toml
├── src/
│   └── scrcpy_overlay/
│       ├── __init__.py
│       ├── __main__.py
│       ├── app.py
│       ├── core/
│       │   ├── __init__.py
│       │   ├── models.py
│       │   ├── config.py
│       │   ├── adb.py
│       │   ├── xml_parser.py
│       │   ├── coordinates.py
│       │   ├── window_tracker.py
│       │   ├── macro.py
│       │   └── flow_diff.py
│       └── ui/
│           ├── __init__.py
│           ├── workers.py
│           ├── grid_picker.py
│           ├── overlay.py
│           ├── dock.py
│           ├── adb_terminal.py
│           ├── macro_dialog.py
│           ├── recorder_dialog.py
│           └── mock_window.py
└── tests/
    ├── test_adb.py
    ├── test_xml_parser.py
    ├── test_coordinates.py
    ├── test_macro.py
    ├── test_flow_diff.py
    └── test_config.py
```

**Structure Decision**: Standard `src/` layout with `pyproject.toml` so `pytest` and `python -m scrcpy_overlay` work cleanly without `sys.path` hacks.

## Complexity Tracking

No constitution violations; no complexity exceptions required.
