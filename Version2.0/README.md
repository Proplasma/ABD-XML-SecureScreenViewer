# ScrcpySecureOverlay v2.0.2

Phiên bản viết lại chuẩn hóa theo kiến trúc modular (**GitHub Spec Kit**) của `OldTool` (`StickyQtscrcpyXMLReader`).

## Điểm mới ở v2.0.2
- **Dock 1 cột mặc định bên trái:** Giao diện thanh công cụ tối ưu không gian (`164px`), bám bên trái cửa sổ điện thoại và có nút `⬓ Trên/Dưới` để đổi vị trí linh hoạt.
- **Ghim cứng cửa sổ (`📌 Ghim cửa sổ`):** Khóa chặt tool vào cửa sổ `Phone-<serial>` đang chọn, không bị nhảy sang máy khác khi cắm nhiều thiết bị.
- **Copy Text nhanh (`📋 Copy Text` / `Ctrl+C` / Chuột phải):** Lấy nhanh nội dung text bất kỳ trên màn hình vào Clipboard.
- **Log thao tác trực tiếp (`📜 Log thao tác ▾`) & File Log:** Xem lịch sử thao tác ngay trên Dock hoặc trong `%APPDATA%\ScrcpySecureOverlay\app.log` và `crash.log`.
- **An toàn & Ổn định:** Bỏ qua wrapper `.bat`/`.cmd` (chỉ nhận `adb.exe` thật), đọc XML trực tiếp trên RAM (không tạo file rác `/sdcard/`), bật Per-Monitor DPI Awareness v2.

## Cấu trúc thư mục
- `src/scrcpy_overlay/core/`: Logic thuần (`adb.py`, `xml_parser.py`, `coordinates.py`, `window_tracker.py`, `macro.py`, `flow_diff.py`, `config.py`, `logger.py`, `models.py`).
- `src/scrcpy_overlay/ui/`: Giao diện PySide6 (`overlay.py`, `dock.py`, `grid_picker.py`, `adb_terminal.py`, `macro_dialog.py`, `recorder_dialog.py`, `workers.py`, `mock_window.py`).
- `tests/`: 18 kiểm thử tự động `pytest` (bao gồm unit test tầng `core/` và UI stress test).
- `specs/001-scrcpy-secure-overlay-v2/`: Hồ sơ Spec Kit (`spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/`, `tasks.md`).
- `USER_GUIDE.md`: [Hướng dẫn sử dụng chi tiết](USER_GUIDE.md).

## Khởi chạy & Kiểm thử
```powershell
# Chạy bằng file .bat tiện lợi (khuyên dùng)
.\run_overlay.bat

# Hoặc chạy qua Python module
python -m scrcpy_overlay           # Chế độ thật (tự tìm Phone-<serial>)
python -m scrcpy_overlay --demo    # Chế độ Demo (không cần cắm điện thoại)
python -m scrcpy_overlay --portable # Lưu config/macros ngay trong thư mục chạy

# Chạy toàn bộ unit & UI stress tests
pytest -v
```
