# ABD-XML-SecureScreenViewer

Công cụ lớp phủ trong suốt (Transparent Interactive Overlay) bám dính theo cửa sổ QtScrcpy/Scrcpy trên Windows, hỗ trợ soi cây XML (`FLAG_SECURE`), chia lưới bàn phím ảo, vẽ khung `#Container`, terminal ADB cô lập thiết bị, Macro và XML Flow Recorder.

## Cấu trúc kho mã nguồn
- `OldTool/`: Mã nguồn v1 (`StickyQtscrcpyXMLReader`) giữ làm bản tham chiếu.
- `Version2.0/`: Phiên bản viết lại theo quy trình GitHub Spec Kit (`PySide6`, tách tầng `core/` và `ui/`, hỗ trợ Per-Monitor DPI, Ghim cửa sổ, Dock bên trái/trên-dưới, và bộ unit test `pytest`).

## Khởi chạy nhanh (Version 2.0)
```powershell
cd Version2.0
.\run_overlay.bat
```
Hoặc chạy kiểm thử:
```powershell
cd Version2.0
pytest -v
```
