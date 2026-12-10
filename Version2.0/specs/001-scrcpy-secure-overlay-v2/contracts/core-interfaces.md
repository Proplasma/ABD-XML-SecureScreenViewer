# Core Module Contracts: ScrcpySecureOverlay v2.0

## `core.adb`
- `discover_adb_binary(custom_path: Optional[str] = None) -> Optional[str]`
- `list_connected_serials(adb_path: str) -> list[str]`
- `normalize_adb_command(raw_cmd: str, serial: str, adb_path: str) -> list[str]`
  - Strips any user-supplied `adb` prefix and any existing `-s <other_serial>`, injecting `["-s", serial]` for device-scoped commands while leaving global commands (`devices`, `version`, `start-server`, `kill-server`) intact.
- `dump_xml_in_memory(serial: str, device_client: Any = None, adb_path: str = "adb") -> str`
  - Uses `device_client.dump_hierarchy()` first; falls back to `adb -s <serial> exec-out uiautomator dump /dev/tty` without writing `/sdcard/` temp files.

## `core.xml_parser`
- `parse_bounds(bounds_str: str) -> Optional[Bounds]`
- `parse_hierarchy(xml_text: str) -> tuple[UiNode, int, int]` (returns root `UiNode`, `phone_w`, `phone_h`)
- `flatten_nodes(root: UiNode) -> list[UiNode]`
- `filter_nodes(nodes: list[UiNode], mode: FilterMode) -> list[UiNode]`
- `generate_u2_selector(node: UiNode) -> str`
- `generate_xpath(node: UiNode) -> str` (uses `sibling_index` when siblings share class/attributes)
- `detect_keyboard_candidates(nodes: list[UiNode], phone_w: int, phone_h: int) -> list[UiNode]`
- `mask_sensitive_xml(xml_text: str) -> str` (masks `text` on `password="true"` nodes)

## `core.coordinates`
- `device_to_overlay(dx: int, dy: int, phone_w: int, phone_h: int, overlay_w: int, overlay_h: int) -> tuple[int, int]`
- `overlay_to_device(ox: int, oy: int, phone_w: int, phone_h: int, overlay_w: int, overlay_h: int) -> tuple[int, int]`
- `compute_grid_cells(bounds: Bounds, rows: int, cols: int) -> list[tuple[int, int, Bounds]]`
- `default_4x3_key_map() -> dict[str, tuple[int, int]]`

## `core.flow_diff`
- `compute_xml_fingerprint(xml_text: str) -> str` (MD5 of structural skeleton)
- `compute_jaccard_similarity(xml_a: str, xml_b: str) -> float` (0.0–1.0)
- `should_capture_snapshot(prev_focus: str, curr_focus: str, prev_xml: str, curr_xml: str, mode: str, threshold: float) -> bool`
