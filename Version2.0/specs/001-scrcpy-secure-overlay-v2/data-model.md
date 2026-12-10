# Data Model: ScrcpySecureOverlay v2.0

## Entities

### 1. `Bounds`
- `x1: int`, `y1: int`, `x2: int`, `y2: int` (device pixel coordinates)
- Derived properties: `width`, `height`, `area`, `center_x`, `center_y`
- Validation: `width > 0` and `height > 0`

### 2. `UiNode`
- `node_id: str` (deterministic tree path id)
- `bounds: Bounds`
- `class_name: str`
- `resource_id: str`
- `short_id: str`
- `text: str`
- `content_desc: str`
- `package: str`
- `clickable: bool`
- `focused: bool`
- `password: bool`
- `is_input: bool`
- `sibling_index: int` (1-based index among siblings with same `class_name`)
- `parent: Optional[UiNode]`
- `children: list[UiNode]`
- `grid: Optional[GridConfig]` (optional user-applied Word-style grid)

### 3. `GridConfig`
- `rows: int` (>= 1)
- `cols: int` (>= 1)
- `key_map: dict[str, tuple[int, int]]` (optional mapping e.g. `"1" -> (0, 0)`, `"Backspace" -> (3, 2)`)
- Cell calculation: `cell_center(row, col, bounds) -> (cx, cy)`

### 4. `CustomContainer`
- `name: str` (`#Container01`, `#Container02`, ...)
- `bounds: Bounds`
- `grid: Optional[GridConfig]`
- `is_custom: Literal[True]`

### 5. `MacroStep` & `MacroProfile`
- `MacroStep`: `action_type` (`"tap"` | `"key"`), `x: Optional[int]`, `y: Optional[int]`, `key: Optional[str]`, `delay_ms: int` (50–5000)
- `MacroProfile`: `name: str`, `steps: list[MacroStep]`, `created_at: str`

### 6. `RecorderSettings` & `FlowSnapshot`
- `RecorderSettings`: `output_dir: str`, `create_session_subfolder: bool`, `poll_interval_ms: int`, `debounce_ms: int`, `detection_mode` (`"focus"` | `"xml_hash"` | `"hybrid"`), `similarity_threshold: float`, `trigger_on_interaction: bool`, `max_screens: int`, `mask_sensitive_text: bool`, `open_folder_on_stop: bool`
- `FlowSnapshot`: `index: int`, `activity: str`, `xml_hash: str`, `file_path: str`, `timestamp: str`
