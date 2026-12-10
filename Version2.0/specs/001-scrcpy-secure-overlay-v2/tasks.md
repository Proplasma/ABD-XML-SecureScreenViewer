---

description: "Actionable task list for ScrcpySecureOverlay v2.0"
---

# Tasks: ScrcpySecureOverlay v2.0

**Input**: Design documents from `/specs/001-scrcpy-secure-overlay-v2/`  
**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/core-interfaces.md`

## Phase 1: Setup (Shared Infrastructure)

- [ ] T001 Create `Version2.0/pyproject.toml` with `PySide6`, `uiautomator2`, `pytest`, and package metadata
- [ ] T002 Create package directories `Version2.0/src/scrcpy_overlay/{core,ui}` and `Version2.0/tests/` with `__init__.py` files
- [ ] T003 [P] Install `pytest` (if missing) and editable package (`pip install -e .`) for local test execution

---

## Phase 2: Foundational (Blocking Prerequisites)

- [ ] T004 [P] Define core dataclasses (`Bounds`, `GridConfig`, `UiNode`, `CustomContainer`, `MacroStep`, `MacroProfile`, `RecorderSettings`, `FlowSnapshot`, `FilterMode`) in `src/scrcpy_overlay/core/models.py`
- [ ] T005 [P] Implement user config path resolution (`%APPDATA%\ScrcpySecureOverlay` + `--portable` / `SCRCPY_OVERLAY_HOME`) and settings load/save in `src/scrcpy_overlay/core/config.py`
- [ ] T006 [P] Implement `core/adb.py` (`discover_adb_binary`, `list_connected_serials`, `normalize_adb_command`, `dump_xml_in_memory`, `extract_window_focus`)
- [ ] T007 [P] Write unit tests for config & ADB isolation in `tests/test_config.py` and `tests/test_adb.py`

**Checkpoint**: Foundation ready — `pytest` passes for config and ADB modules.

---

## Phase 3: User Story 1 - Sticky Window Tracking & Interactive XML Overlay (Priority: P1) 🎯 MVP

**Goal**: Track `Phone-<serial>` accurately without jitter, scan XML in memory into a `UiNode` tree, render interactive overlay + 2-tier external dock, and forward clicks/keys.

**Independent Test**: `pytest tests/test_xml_parser.py tests/test_coordinates.py` passes; launching `python -m scrcpy_overlay --demo` opens Mock window + Dock + Overlay and scans/clicks elements.

- [ ] T008 [P] [US1] Implement `core/xml_parser.py` (`parse_bounds`, `parse_hierarchy`, `flatten_nodes`, `filter_nodes`)
- [ ] T009 [P] [US1] Implement `core/coordinates.py` (`device_to_overlay`, `overlay_to_device`, `compute_grid_cells`, `default_4x3_key_map`)
- [ ] T010 [P] [US1] Implement `core/window_tracker.py` (Win32 `EnumWindows`, `GetClientRect`, `ClientToScreen`, `GetDpiForWindow`, geometry-change guard)
- [ ] T011 [P] [US1] Write unit tests in `tests/test_xml_parser.py` and `tests/test_coordinates.py`
- [ ] T012 [US1] Implement `ui/workers.py` (`XMLScannerWorker`, `TapWorker`) using `core.adb` and `core.xml_parser`
- [ ] T013 [US1] Implement `ui/mock_window.py` (`MockQtScrcpyWindow` for `--demo` testing without a physical phone)
- [ ] T014 [US1] Implement `ui/dock.py` (`ExternalControlDock` 2-tier toolbar, taskbar-aware positioning, filter bar, no `adjustSize()` in tick loop, no `QGraphicsDropShadowEffect`)
- [ ] T015 [US1] Implement `ui/overlay.py` (`TransparentOverlay` with Cyan/Purple/Amber rendering, blinking I-Beam cursor, manual toggle mode, hardware `0-9`/`Backspace`/`Enter` forwarding)

---

## Phase 4: User Story 2 - Custom Container Drawing, Word-Style Grid & Keyboard Auto-Detection (Priority: P2)

**Goal**: Support `F9` custom `#Container01` drawing, Word-style `R x C` grid picker, `Ctrl+K` keyboard region heuristics, and overlapping-element picker submenu.

- [ ] T016 [P] [US2] Implement `detect_keyboard_candidates` in `src/scrcpy_overlay/core/xml_parser.py` and add unit tests in `tests/test_xml_parser.py`
- [ ] T017 [US2] Implement `ui/grid_picker.py` (`GridMatrixWidget`, `WordTablePickerPopup`)
- [ ] T018 [US2] Wire `F9` container drawing, `Ctrl+K` auto-detect, `🎹 Bàn phím` filter, and `🎯 Chọn khung khác...` overlapping picker into `ui/overlay.py`

---

## Phase 5: User Story 3 - Automation Selector Helper & Context Inspection (Priority: P2)

**Goal**: Right-click any node/container to copy `uiautomator2` selector, sibling-indexed XPath, click coordinates, or inspect full attributes.

- [ ] T019 [P] [US3] Implement `generate_u2_selector` and sibling-indexed `generate_xpath` in `src/scrcpy_overlay/core/xml_parser.py` with tests in `tests/test_xml_parser.py`
- [ ] T020 [US3] Add context menu actions and Full Attributes inspector dialog to `src/scrcpy_overlay/ui/overlay.py`

---

## Phase 6: User Story 4 - Device-Isolated Quick ADB Terminal (Priority: P3)

**Goal**: Provide Hacker-style ADB command dialog strictly enforcing `-s <serial>` via `core.adb.normalize_adb_command`, command history, and quick hardware keys.

- [ ] T021 [US4] Implement `ui/adb_terminal.py` (`AdbCommandDialog`, `AdbCommandWorker`, `CommandLineEdit` history)

---

## Phase 7: User Story 5 - Action Macro Recorder & Playback (Priority: P3)

**Goal**: Record/save/load/play macros (`F8`) and export `uiautomator2` Python scripts.

- [ ] T022 [P] [US5] Implement `core/macro.py` (load/save `macros.json`, `export_u2_script`) and unit tests in `tests/test_macro.py`
- [ ] T023 [US5] Implement `ui/macro_dialog.py` (`MacroManagerDialog`, `MacroPlaybackWorker`) and connect to `ui/overlay.py` & `ui/dock.py`

---

## Phase 8: User Story 6 - XML Flow Watcher & Export (Priority: P4)

**Goal**: Export in-memory XML (`window_dump.xml` + timestamped copy) and run background Flow Watcher with focus/MD5/Jaccard diffing, `flow_map.json`, and optional sensitive-text masking.

- [ ] T024 [P] [US6] Implement `core/flow_diff.py` (`compute_xml_fingerprint`, `compute_jaccard_similarity`, `should_capture_snapshot`, `mask_sensitive_xml`) and unit tests in `tests/test_flow_diff.py`
- [ ] T025 [US6] Implement `ui/recorder_dialog.py` (`XmlRecorderSettingsDialog`, `XmlFlowWatcherThread`) and wire XML export + Flow toggle into `ui/dock.py` & `ui/overlay.py`

---

## Phase 9: Polish & Cross-Cutting Concerns

- [x] T026 Implement canonical entrypoint `src/scrcpy_overlay/app.py` and `src/scrcpy_overlay/__main__.py` (`--demo`, `--portable`, Per-Monitor DPI awareness, `setQuitOnLastWindowClosed(False)`)
- [x] T027 Run full `pytest -v` suite and verify `--demo` launch smoke test
- [x] T028 Add `Version2.0/README.md` documenting v2 architecture, CLI flags, and test instructions

## Phase 10: v2.0.2 UX, Stability & Logging Enhancements

- [x] T029 Add `run_overlay.bat` launcher with UTF-8 console and non-zero exit code pause (`%errorlevel% neq 0`)
- [x] T030 Update `core/adb.py` `discover_adb_binary()` to ignore `.bat`/`.cmd` wrappers and prioritize real `adb.exe`
- [x] T031 Redesign `ui/dock.py` as a 1-column left sidebar by default with `Trên/Dưới` toggle, `Ghim cửa sổ` lock, and opaque native rendering (no GDI layered-window crash)
- [x] T032 Add quick text copy (`📋 Copy Text` mode, `Ctrl+C` hover copy, top context-menu item) in `ui/overlay.py`
- [x] T033 Add `core/logger.py` (`app.log` + `crash.log` + `faulthandler` + Qt handler), expandable `📜 Log thao tác ▾` drawer, and `tests/test_ui_stress.py`
