# ScrcpySecureOverlay v2.0

Phiên bản viết lại chuẩn hóa theo kiến trúc modular (Spec Kit) của `OldTool` (`StickyQtscrcpyXMLReader`).

## Cấu trúc thư mục
- `src/scrcpy_overlay/core/`: Logic thuần (ADB isolation, Zero-temp XML retrieval, Tree-preserving XML DOM & XPath, Coordinate/Grid math, Window Tracker DPI-aware, Macro, Flow Diff & Masking).
- `src/scrcpy_overlay/ui/`: Giao diện PySide6 (`TransparentOverlay`, `ExternalControlDock`, `WordTablePickerPopup`, `AdbCommandDialog`, `MacroManagerDialog`, `XmlRecorderSettingsDialog`, `MockQtScrcpyWindow`).
- `tests/`: Bộ kiểm thử tự động `pytest` cho toàn bộ tầng `core/` (không cần điện thoại thật).
- `specs/001-scrcpy-secure-overlay-v2/`: Hồ sơ Spec Kit (`spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/`, `tasks.md`).

## Chạy kiểm thử tự động
```powershell
cd d:\Super-Tool\ADB-XML\Version2.0
pytest -v
```

## Chạy ứng dụng
```powershell
# Chế độ thật (tự tìm cửa sổ Phone-<serial> của QtScrcpy)
python -m scrcpy_overlay

# Chế độ Demo (không cần cắm điện thoại)
python -m scrcpy_overlay --demo

# Chế độ Portable (lưu macros/settings ngay trong thư mục chạy)
python -m scrcpy_overlay --portable
```
