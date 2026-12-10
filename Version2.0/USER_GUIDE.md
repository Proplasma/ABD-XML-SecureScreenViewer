# Hướng Dẫn Sử Dụng — ScrcpySecureOverlay v2.0.2

Tài liệu hướng dẫn chi tiết cách cài đặt, sử dụng các nút công cụ, phím tắt và xử lý sự cố cho **ScrcpySecureOverlay v2.0.2**.

---

## 1. Yêu cầu & Khởi chạy

1. **Yêu cầu môi trường:**
   - Windows 10 / 11 (x64)
   - Python 3.11+ đã cài `PySide6` và `uiautomator2` (`pip install -e .`)
   - Điện thoại Android đã bật **USB Debugging** và đang mở cửa sổ **QtScrcpy** (tiêu đề dạng `Phone-<serial>`).
2. **Cách mở nhanh:**
   - Nháy đúp vào file `run_overlay.bat` trong thư mục `Version2.0`.
   - Cửa sổ CMD sẽ hiển thị tiến trình khởi động `[1/5]` → `[5/5]`, đường dẫn `adb.exe` thật và thiết bị đang kết nối.
   - Thanh công cụ **Dock 1 cột** tự động xuất hiện và bám sát **bên trái** cửa sổ điện thoại.

> **Mẹo:** Muốn thử nghiệm giao diện khi chưa cắm điện thoại, chạy lệnh:
> `run_overlay.bat --demo`

---

## 2. Ý nghĩa các nút trên Thanh Dock (1 cột bên trái)

| Nút | Chức năng |
| :--- | :--- |
| **🔍 Soi XML (F5)** / **🔄 Quét lại** | Quét cây giao diện XML hiện tại trên điện thoại và vẽ khung bao các phần tử lên màn hình. |
| **❌ Tắt XML (ESC)** | Tắt lớp phủ khung XML, trả lại thao tác chuột/phím gốc cho QtScrcpy. |
| **📋 Copy Text** | Bật/tắt chế độ **Click-to-Copy**: bấm chuột trái vào bất kỳ khung nào có chữ để copy vào Clipboard (không bấm xuống điện thoại). |
| **✏️ Vẽ Khung (F9)** | Kéo chuột trái để tự vẽ vùng `#Container01`, `#Container02`... cho các bàn phím bảo mật không có node con trong XML. |
| **📐 Bàn phím (^K)** | Tự động dò tìm vùng bàn phím ảo trên màn hình và mở bảng chia lưới (`Ctrl+K`). |
| **💻 Lệnh ADB** | Mở cửa sổ Terminal ADB cô lập cứng theo `-s <serial>` của máy đang soi. |
| **🎬 Macro (F8)** | Mở trình ghi/phát Macro hoặc phát nhanh Macro đang chọn bằng phím `F8`. |
| **🔴 Flow XML** | Bật/tắt chế độ tự động chụp XML mỗi khi màn hình điện thoại chuyển sang trang mới. |
| **📥 Xuất XML** | Lưu toàn bộ XML hiện tại ra `%USERPROFILE%\Downloads\XMlExtracted\window_dump.xml` (kèm bản sao có timestamp). |
| **⚙️ Cài đặt** | Cấu hình thư mục lưu Flow, chu kỳ poll, ngưỡng tương đồng Jaccard, và tùy chọn che text mật khẩu (`***`). |
| **📌 Ghim cửa sổ** | Khóa cứng tool vào cửa sổ điện thoại hiện tại (`🔒 Đã ghim`), tránh tự nhảy sang cửa sổ `Phone-<serial>` khác. |
| **⬓ Trên/Dưới** ↔ **◧ Bên trái** | Chuyển vị trí thanh Dock giữa dạng **1 cột bên trái** và **thanh ngang bên dưới/trên** cửa sổ điện thoại. |
| **📜 Log thao tác ▾** | Sổ ra / thu gọn khung xem log thao tác và CMD trực tiếp ngay trên Dock. |
| **⏻ Thoát** | Đóng hoàn toàn ứng dụng. |

---

## 3. Bộ lọc phần tử khi Soi XML

Sau khi bấm **Soi XML (`F5`)**, hàng bộ lọc sẽ hiện ra trên Dock kèm tỷ lệ `(hiển thị / tổng)`:
- **Tất cả:** Hiện toàn bộ phần tử hợp lệ.
- **Nút bấm:** Chỉ giữ lại các nút có `clickable="true"`.
- **Ô nhập:** Chỉ hiện các ô nhập liệu (`EditText`, ô PIN, mật khẩu) kèm con trỏ tím nhấp nháy.
- **Có chữ:** Chỉ hiện các phần tử có `text` hoặc `content-desc`.
- **⌨ Bàn phím:** Lọc nhanh các vùng bàn phím ảo và khung `#Container` tự vẽ.

---

## 4. Các cách Copy nhanh 1 dòng Text vào Clipboard

1. **Cách 1 (Click-to-Copy):** Bấm nút **`📋 Copy Text`** trên Dock → click chuột trái vào bất kỳ chữ nào trên màn hình điện thoại → text tự động vào Clipboard. Bấm `ESC` để thoát chế độ.
2. **Cách 2 (Phím tắt nhanh):** Khi đang bật Soi XML, rê chuột lên khung có chữ và nhấn **`Ctrl + C`**.
3. **Cách 3 (Chuột phải):** Chuột phải vào khung → chọn ngay dòng đầu tiên **`📋 Copy Text: "..."`**.

---

## 5. Chia lưới bàn phím bảo mật (Ngân hàng / Ví điện tử)

Với các bàn phím vẽ bằng Canvas/SurfaceView (XML chỉ hiện 1 khung trống hoặc không hiện từng phím số):
1. Nhấn **`F9`** (hoặc nút **`✏️ Vẽ Khung`**), giữ chuột trái kéo bao quanh khu vực bàn phím rồi thả ra → tạo thành `#Container01`.
2. Bảng **Chia lưới kiểu Word** tự động mở ra → chọn **`4×3 (PIN)`** (hoặc kéo chọn số hàng × cột tùy ý).
3. Từ lúc này, bạn có thể click vào từng ô hoặc gõ trực tiếp phím số **`0–9`**, **`Backspace`**, **`Enter`** trên bàn phím máy tính để nhập mã PIN liên tục.
4. Khung `#Container01` được giữ nguyên kể cả khi bạn nhấn `F5` quét lại XML.

*(Nếu màn hình có nhiều khung đè lên nhau, chuột phải và chọn mục **`🎯 Chọn khung khác tại vị trí này...`** để chọn đúng khung mong muốn.)*

---

## 6. Bảng phím tắt tổng hợp

| Phím tắt | Tác dụng |
| :--- | :--- |
| **`F5`** | Soi XML / Quét lại giao diện |
| **`ESC`** | Thoát chế độ Copy Text / Hủy vẽ khung / Tắt Overlay |
| **`F8`** | Phát lại Macro đang chọn |
| **`F9`** | Bật/tắt chế độ vẽ khung `#Container` |
| **`Ctrl + K`** | Tự động nhận diện vùng bàn phím ảo |
| **`Ctrl + C`** | Copy nhanh text của khung đang rê chuột vào Clipboard |
| **`0–9`, `Backspace`, `Enter`** | Gửi phím trực tiếp vào lưới bàn phím hoặc thiết bị |

---

## 7. Xem Log & Xử lý sự cố

- Mở khung **`📜 Log thao tác ▾`** ngay trên Dock để theo dõi mọi thao tác theo thời gian thực.
- Toàn bộ nhật ký chạy và lỗi (nếu có) được lưu tự động tại:
  - `%APPDATA%\ScrcpySecureOverlay\app.log`
  - `%APPDATA%\ScrcpySecureOverlay\crash.log`
- Nếu không thấy cửa sổ điện thoại: kiểm tra tiêu đề cửa sổ QtScrcpy có dạng `Phone-<serial>` hay chưa, và xem đường dẫn `adb.exe` in ra ở cửa sổ CMD lúc khởi động.
