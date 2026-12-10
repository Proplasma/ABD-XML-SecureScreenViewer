# ABD-XML-SecureScreenViewer (ScrcpySecureOverlay v2.0.2)

Công cụ lớp phủ trong suốt (Transparent Interactive Overlay) bám dính theo cửa sổ **QtScrcpy / Scrcpy** trên Windows, giúp vượt màn hình đen `FLAG_SECURE` của Android (app ngân hàng, ví điện tử, nhập PIN/OTP) thông qua cây UI XML (`uiautomator2` / `adb exec-out`).

## Cấu trúc kho mã nguồn
- `OldTool/`: Mã nguồn v1 (`StickyQtscrcpyXMLReader`) giữ làm bản tham chiếu.
- `Version2.0/`: Phiên bản **v2.0.2** viết lại chuẩn hóa theo **GitHub Spec Kit** (`PySide6`, tách tầng `core/` và `ui/`):
  - Thanh Dock **1 cột gọn nhẹ mặc định bên trái** cửa sổ điện thoại (hỗ trợ chuyển `Trên/Dưới`).
  - **Ghim cứng cửa sổ** (`📌 Ghim cửa sổ`) khóa chặt vào thiết bị đang stream.
  - **Copy nhanh 1 dòng text** vào Clipboard (`📋 Copy Text`, `Ctrl+C`, chuột phải).
  - Vẽ khung `#Container` (`F9`), chia lưới kiểu Word 4×3, tự nhận diện bàn phím (`Ctrl+K`), bộ lọc thông minh, Terminal ADB cô lập `-s <serial>`, Macro (`F8`), XML Flow Recorder & che text nhạy cảm.
  - Ghi log thao tác trực tiếp (`📜 Log thao tác ▾`) và file `app.log` / `crash.log`.

## Tài liệu & Khởi chạy nhanh
- 📖 **Hướng dẫn sử dụng chi tiết:** [Version2.0/USER_GUIDE.md](Version2.0/USER_GUIDE.md)
- 🛠️ **Tài liệu kỹ thuật v2.0.2:** [Version2.0/README.md](Version2.0/README.md)

```powershell
cd Version2.0
.\run_overlay.bat
```

Chạy kiểm thử tự động (`18/18` tests):
```powershell
cd Version2.0
pytest -v
```
