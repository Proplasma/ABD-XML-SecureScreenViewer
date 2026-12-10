# Feature Specification: ScrcpySecureOverlay v2.0.2

**Feature Branch**: `001-scrcpy-secure-overlay-v2`  
**Created**: 2026-12-11  
**Updated**: 2026-12-11 (v2.0.2)  
**Status**: Implemented  
**Input**: User description: "Rewrite StickyQtscrcpyXMLReader (OldTool) cleanly in Python with modular architecture, fixing technical debt (monolith, temp file dumps, flat XML DOM, 50ms polling jitter, HiDPI issues, hardcoded paths, missing tests) while preserving and refining all core features."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Sticky Window Tracking & Interactive XML Overlay (Priority: P1)

As a QA tester or developer mirroring an Android device via QtScrcpy/Scrcpy, I want an external control dock and a transparent interactive overlay that automatically tracks the phone window (`Phone-<serial>`), scans the live UI hierarchy (bypassing `FLAG_SECURE` black screens), highlights clickable buttons and input fields, and lets me click or type continuously without the overlay closing after each tap.

**Why this priority**: This is the core value proposition of the tool—enabling inspection and interaction with `FLAG_SECURE`-protected Android screens.

**Independent Test**: Launch the tool targeting a `Phone-<serial>` window (or built-in demo/mock window), activate XML Scan, verify bounding boxes align with the client area across moves/resizes/DPI scaling, filter elements, and click elements or press hardware `0-9` / `Backspace` / `Enter` keys without the overlay dismissing.

**Acceptance Scenarios**:

1. **Given** a QtScrcpy window titled `Phone-<serial>` is open on Windows, **When** the application starts, **Then** the external control dock attaches cleanly outside the phone window (below or above if near the taskbar) without overlapping the phone screen or causing layout jitter.
2. **Given** the user clicks "Scan XML" (or presses `F5`), **When** the UI hierarchy is retrieved in memory, **Then** interactive elements are rendered with distinct visual styles (buttons/text vs. input/PIN fields with blinking cursor) and element counts `(visible/total)` are shown on the filter bar.
3. **Given** the overlay is active, **When** the user clicks a scanned element or presses `0-9` / `Backspace` / `Enter`, **Then** the tap/key action is forwarded to the exact device coordinates on the target `<serial>` and the overlay remains active until manually dismissed (`ESC` or Close button).

---

### User Story 2 - Custom Container Drawing, Word-Style Grid & Keyboard Auto-Detection (Priority: P2)

As a user interacting with custom Canvas/SurfaceView secure keypads (such as banking or e-wallet PIN pads that expose only a single blank container in XML), I want to auto-detect the keypad region (`Ctrl+K`) or draw a custom `#Container01` box (`F9`), split it into an `R x C` grid (e.g., 4x3 numeric pad) via a Word-style drag-and-drop picker, and resolve overlapping XML boxes via a context menu picker.

**Why this priority**: Many real-world `FLAG_SECURE` screens use custom-drawn PIN pads where individual keys are absent from XML; without grid division and custom containers, those screens cannot be operated.

**Independent Test**: Activate draw mode (`F9`), drag a rectangle to create `#Container01`, select a 4x3 grid in the popup, verify `#Container01` persists across `F5` rescans and all filter modes, and verify clicking or pressing `0-9` targets the corresponding grid cells.

**Acceptance Scenarios**:

1. **Given** XML scan mode is active, **When** the user presses `F9` and drags across the overlay, **Then** a live dashed preview with dimensions `[W×H px]` appears and releasing the mouse creates `#Container01` and opens the grid picker.
2. **Given** a container or XML node has a 4x3 grid applied, **When** the user clicks a cell or presses `0-9` / `Backspace`, **Then** the center coordinate of the matching cell is tapped on the target device.
3. **Given** multiple XML nodes overlap at a clicked point, **When** the user right-clicks that point, **Then** the context menu includes a submenu listing all overlapping frames ordered by area so the user can target any parent or child node.

---

### User Story 3 - Automation Selector Helper & Context Inspection (Priority: P2)

As an automation engineer, I want to right-click any element on the overlay to copy accurate `uiautomator2` selectors, sibling-indexed XPaths, device click coordinates, or view full node attributes.

**Why this priority**: Speeds up writing test scripts and fixes v1's flat-DOM XPath inaccuracy.

**Independent Test**: Right-click an element in a parsed XML tree containing sibling nodes with identical class/text and verify the generated XPath includes accurate sibling indices and copies cleanly to the clipboard.

**Acceptance Scenarios**:

1. **Given** a parsed XML hierarchy tree, **When** the user right-clicks a node and selects "Copy XPath", **Then** a valid XPath with accurate sibling indexing (when siblings share class/attributes) is copied to the clipboard.
2. **Given** any node, **When** the user selects "View Full Attributes", **Then** a dialog displays `resource-id`, `class`, `text`, `content-desc`, `bounds`, `clickable`, `focused`, `password`, and `package`.

---

### User Story 4 - Device-Isolated Quick ADB Terminal (Priority: P3)

As a user with multiple Android devices connected, I want an independent quick ADB command terminal bound strictly to the active window's `<serial>` so that any command I run (even if I omit `-s` or mistype another `-s`) is safely isolated to that device, with command history and quick hardware buttons (Home, Back, Power, Menu, IP, Resolution).

**Why this priority**: Prevents accidental commands on the wrong device and eliminates `more than one device/emulator` errors.

**Independent Test**: Pass various raw command strings (`shell input keyevent 3`, `adb devices`, `adb -s OTHER shell ls`) through the command normalizer/isolator and verify the target `<serial>` is strictly enforced without mutating global commands like `devices`.

**Acceptance Scenarios**:

1. **Given** an active device serial `R3CT104B80P`, **When** the user enters `shell getprop ro.product.model` or `adb -s WRONG shell getprop`, **Then** the command executes with `-s R3CT104B80P`.
2. **Given** the terminal is open, **When** the user presses Up/Down arrows, **Then** previous commands in the session history are recalled.

---

### User Story 5 - Action Macro Recorder & Playback (Priority: P3)

As a tester performing repetitive PIN entries or login sequences, I want to record tap and key actions into named macro profiles, customize per-step delays, play them back with visual click feedback (`F8`), and export them as ready-to-run automation scripts.

**Why this priority**: Automates repetitive manual flows directly from the overlay.

**Independent Test**: Record a sequence of steps into a profile, save/reload from the user config directory, replay with mocked device executor verifying step order and delays, and export script text.

**Acceptance Scenarios**:

1. **Given** macro recording is active, **When** the user clicks overlay elements or presses numeric keys, **Then** each step is recorded with coordinates/key and configurable delay.
2. **Given** a saved macro profile, **When** the user triggers playback (`F8` or Play), **Then** steps execute sequentially against the active `<serial>` with visual feedback.

---

### User Story 6 - XML Flow Watcher & Export (Priority: P4)

As a QA analyst mapping app screens, I want to export the current XML hierarchy in memory (`window_dump.xml` + timestamped copy) or run an automated Flow Watcher that detects screen transitions (via window focus and/or XML structural fingerprint + Jaccard similarity), optionally masks sensitive PIN/password text, and saves snapshots plus a `flow_map.json` summary.

**Why this priority**: Enables multi-screen UI mapping without manual `F5` + export on every screen.

**Independent Test**: Feed sequential XML snapshots (identical, slightly changed above similarity threshold, and new screen below threshold) to the flow diff engine and verify deduplication, sensitive-text masking, and `flow_map.json` generation.

**Acceptance Scenarios**:

1. **Given** Flow Recording is enabled, **When** the device transitions to a new screen whose structural similarity falls below the configured threshold (default 85%), **Then** a new snapshot is saved and recorded in `flow_map.json`.
2. **Given** sensitive masking is enabled in settings, **When** an XML snapshot containing `password="true"` nodes is saved, **Then** the sensitive text value is masked before writing to disk.

---

### Edge Cases

- **No device or QtScrcpy window found**: Dock stays alive in standby/disconnected state with clear status message and allows demo/mock mode or manual retry without crashing.
- **Multiple QtScrcpy windows open**: User can switch or bind to a specific `Phone-<serial>` window; overlay and ADB commands follow the selected window.
- **Window minimized, closed, or dragged across monitors with different DPI**: Overlay hides when minimized/closed, and recalculates logical/physical geometry cleanly when restored or moved across DPI boundaries.
- **Malformed or empty XML from device**: Scanner reports a non-fatal error message on the status bar and preserves any existing `#Container` boxes.
- **Closing secondary dialogs while overlay is hidden**: Application MUST NOT exit unexpectedly (`quitOnLastWindowClosed` disabled; exits only on explicit Quit action).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST track the target QtScrcpy/Scrcpy client area (`Phone-<serial>`) without layout-loop jitter or GDI layered-window errors, hiding the overlay when idle or minimized.
- **FR-002**: System MUST retrieve the Android UI hierarchy directly into memory without leaving temporary XML files on the device's `/sdcard/` storage.
- **FR-003**: System MUST parse the XML hierarchy into a tree structure preserving parent-child and sibling relationships, computing bounding boxes, element categories (`clickable`, `input`, `has_text`, `all`), and sibling-indexed XPath + `uiautomator2` selectors.
- **FR-004**: System MUST provide an external control dock anchored by default as a compact 1-column sidebar on the left side of the phone window, with a toggle to switch to a horizontal bar below/above the window (auto-flipping above if near the Windows taskbar), including element filters, scan/close controls, window pin/lock (`Ghim cửa sổ`), expandable live action log drawer (`Log thao tác`), and action triggers.
- **FR-005**: System MUST support manual toggle mode (overlay stays open after clicks until `ESC` or Close), hardware key forwarding (`0-9`, Numpad, `Backspace`, `Enter`), quick text copying to clipboard (Click-to-Copy mode, `Ctrl+C` on hover, and top context-menu item), custom container drawing (`F9`), Word-style `R x C` grid division, keyboard region auto-detection (`Ctrl+K`), and an overlapping-elements context submenu.
- **FR-006**: System MUST enforce `-s <device_serial>` isolation on all device-targeted ADB commands in both interactive actions and the built-in ADB terminal, and MUST resolve real `adb.exe` binaries while ignoring `.bat`/`.cmd` wrappers.
- **FR-007**: System MUST support Macro recording, persistent storage in the standard user config directory (no hardcoded author paths), playback (`F8`), and script export.
- **FR-008**: System MUST support XML export and automated Flow Recording with configurable polling/debounce intervals, Activity Focus + MD5/Jaccard change detection, `flow_map.json` generation, and optional sensitive-text masking.
- **FR-009**: System MUST handle Windows Per-Monitor DPI scaling when mapping between Windows screen coordinates, overlay logical coordinates, and Android device pixel coordinates.
- **FR-010**: System MUST record runtime actions, Qt warnings, and crash/exception traces to persistent `app.log` and `crash.log` files in the application data directory as well as the live CMD console and Dock log drawer.

### Key Entities

- **UiNode**: Tree node representing an Android UI element (`bounds`, `class`, `resource_id`, `text`, `content_desc`, `clickable`, `focused`, `password`, `children`, `parent`, `sibling_index`).
- **CustomContainer**: User-drawn rectangular region (`#Container01`, etc.) in device coordinates with optional `GridConfig` (`rows`, `cols`, key mapping) that persists across XML rescans.
- **DeviceSession**: Active connection state binding a `Phone-<serial>` window handle, device resolution `(w, h)`, and ADB/`uiautomator2` target.
- **MacroProfile**: Named sequence of `MacroStep` items (`action_type`, `x`, `y`, `key`, `delay_ms`).
- **FlowSession**: Recorded sequence of `FlowSnapshot` entries (`index`, `activity`, `xml_hash`, `file_path`, `timestamp`) and transition metadata (`flow_map.json`).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: All core logic modules (XML DOM parsing, XPath/selector generation, coordinate & DPI mapping, grid calculation, ADB command isolation, macro serialization, flow diffing & masking) pass 100% of automated unit tests without a connected Android device.
- **SC-002**: Window tracking produces zero layout-oscillation jitter when the target window is stationary and updates overlay geometry within 100ms when the target window moves or resizes.
- **SC-003**: XML export and Flow Watcher complete hierarchy capture with zero temporary files created on `/sdcard/`.
- **SC-004**: Single canonical application entrypoint launches cleanly on Windows 10/11 with zero hardcoded developer-specific file paths.

## Assumptions

- Target operating system is Windows 10/11 (x64) with Python 3.11+ and `adb` available via `PATH`, bundled directory, or user configuration.
- `OldTool/` remains read-only as the v1 reference baseline; all v2 development happens inside `Version2.0/`.
- When a physical device is not connected during development or testing, the built-in demo/mock window mode and unit test suite provide full verification of core and UI behaviors.
