<!--
Sync Impact Report:
- Version change: template -> 1.0.0
- Modified principles: Initialized Principles I-V for ScrcpySecureOverlay v2.0
- Added sections: Technical Stack & Constraints, Quality Gates & Workflow, Governance
- Removed sections: None
- Follow-up TODOs: None
-->
# ScrcpySecureOverlay v2.0 Constitution

## Core Principles

### I. Modular Architecture (Core vs. UI Separation)
All application logic MUST be separated into cohesive, single-responsibility Python modules under a clean package layout (`core/` for ADB, XML DOM, window tracking, macro, flow recording, and configuration; `ui/` for the transparent overlay, external control dock, and dialogs). Single-file monoliths and manual file duplication (such as v1's dual-file sync) are prohibited; the project MUST have one canonical entrypoint.

### II. Device Isolation & Zero-Temp ADB I/O
Every ADB command or `uiautomator2` operation targeting a connected device MUST explicitly bind to the active window's `device_serial` (`-s <serial>`), preventing cross-device collisions when multiple phones are attached. XML hierarchy acquisition MUST stream directly into memory (via `uiautomator2` HTTP/atx-agent or `adb exec-out`) rather than writing temporary dump files to `/sdcard/` and pulling them.

### III. Test-First & Deterministic Core (NON-NEGOTIABLE)
Pure core modules—including XML DOM tree parsing, `bounds` parsing, sibling-indexed XPath & `uiautomator2` selector generation, HiDPI coordinate transformation, grid matrix cell calculation, Jaccard/MD5 flow similarity, ADB command sanitization, and macro JSON/Python export—MUST be independently testable via `pytest` without requiring a physical Android device or live QtScrcpy window.

### IV. Windows-Native Precision & HiDPI Safety
Sticky window tracking and overlay rendering MUST be Per-Monitor DPI-aware, eliminate layout-loop jitter (never calling unconditional `adjustSize()` inside tracking ticks), and avoid unsupported GDI layered-window effects (such as `QGraphicsDropShadowEffect` on `WA_TranslucentBackground` windows). Window-tracking updates MUST only trigger geometry sync when the target window actually moves, resizes, or changes visibility.

### V. Clean Configuration, Security & Observability
No personal/machine-specific absolute paths may be hardcoded in source code. User macros, recorder settings, and logs MUST resolve via configurable/standard application data paths with portable fallback. Sensitive fields (`password="true"` or PIN inputs) MUST support optional masking when exporting XML flows or logs, and all background workers MUST emit structured status/error signals rather than failing silently.

## Technical Stack & Constraints

- **Language & Runtime**: Python 3.11+ on Windows 10/11 (x64).
- **GUI Framework**: PySide6 (primary) with clean widget/painter abstractions.
- **Android Automation**: `uiautomator2` + standard `adb` CLI discovery (`PATH`, bundled `adb.exe`, or user-configured path).
- **Testing & Tooling**: `pytest` for unit and integration-contract tests; `pyproject.toml` for package metadata and dependencies.

## Quality Gates & Workflow

- All changes MUST follow Spec Kit artifacts (`spec.md` -> `plan.md` -> `tasks.md`) before implementation.
- Core modules MUST maintain deterministic `pytest` coverage and pass `pytest` after every implementation phase.
- Existing `OldTool/` source MUST remain untouched as the v1 reference baseline.

## Governance

This Constitution supersedes ad-hoc coding practices in `Version2.0`. Amendments require updating this file with a semantic version bump (`MAJOR.MINOR.PATCH`) and a Sync Impact Report. All implementation tasks and reviews MUST verify compliance with Principles I–V.

**Version**: 1.0.0 | **Ratified**: 2026-12-11 | **Last Amended**: 2026-12-11
