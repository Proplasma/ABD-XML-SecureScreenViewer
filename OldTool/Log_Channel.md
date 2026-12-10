09:20 05/10/2026

Cập nhật tính năng & Khắc phục lỗi chọn khung giao diện (Custom Container Drawing & Keyboard Region Detection):
- Công cụ vẽ khung Container tùy chỉnh (#Container01, #Container02,...):
  + Bổ sung nút [✏️ Vẽ Khung] (phím F9) màu vàng hổ phách (Amber Gold) trên thanh Dock điều khiển (hiển thị khi đang soi XML).
  + Kéo thả chuột trái tự do để vẽ vùng container bao quanh bàn phím ảo, bàn phím bảo mật ngân hàng (Canvas/SurfaceView/custom PIN pad không có node XML con) hoặc bất kỳ cụm widget mong muốn nào.
  + Tự động đánh số tuần tự chuyên nghiệp: #Container01, #Container02,...
  + Xem trước kích thước thời gian thực dạng badge vàng hổ phách neon `✏️ #Container01 [W×H px]` và đường viền nét đứt khi kéo chuột.
  + Tự động mở bảng chọn lưới phong cách Word (WordTablePickerPopup 4x3) ngay khi buông chuột.
  + Hỗ trợ đầy đủ menu ngữ cảnh chuột phải trên khung tự vẽ:
    * 📐 Chia lưới bàn phím ảo 4×3 (Word-Style).
    * 🗑 Xóa khung tự vẽ riêng lẻ (#Container01) hoặc xóa toàn bộ.
    * 📋 Copy uiautomator2 selector, XPath, Tọa độ click.
  + Điều hướng phím số (Numpad / 0-9) trực tiếp tới các ô tương ứng trên khung #Container đã chia lưới.
  + Cơ chế bảo lưu thông minh: Khung tự vẽ #Container không bị mất khi bấm quét lại XML (F5 / Quét lại) và luôn hiển thị xuyên suốt mọi bộ lọc giao diện.
- Nhận diện và phát hiện vùng bàn phím ảo (Virtual Keypad / PIN Pad Auto-Detection):
  + Thuật toán heuristics tự động tính điểm dựa trên từ khóa nhận dạng ("keyboard", "keypad", "pin", "number", "pass", "dialpad", "secure",...) kết hợp vị trí nửa dưới màn hình (y1 >= 38% chiều cao) và kích thước container lớn.
  + Bổ sung tùy chọn lọc [⌨ Bàn phím] trên hàng bộ lọc của thanh Dock điều khiển: Lọc nhanh chỉ giữ lại các vùng bàn phím và khung #Container tự vẽ.
  + Menu ngữ cảnh và phím tắt Ctrl+K: Tự động phát hiện vùng bàn phím và kích hoạt chia lưới ngay lập tức.
- Menu giải quyết xung đột khung lồng nhau (Overlapping Elements Picker):
  + Khi chuột phải vào vị trí có nhiều khung XML đè lên nhau (ví dụ ViewGroup cha chứa nhiều node con hoặc #Container nằm trong FrameLayout), hệ thống tự động nhận diện tất cả các khung tại tọa độ click và sắp xếp theo diện tích.
  + Bổ sung Submenu thông minh: `🎯 Chọn khung khác tại vị trí này (N khung)...` cho phép lập trình viên dễ dàng chuyển đổi sang chọn bất kỳ khung cha/khung con nào mà không bị che khuất.
- Sửa lỗi TypeError unhashable type 'dict' khi kích hoạt bộ lọc bàn phím.
- Đồng bộ toàn bộ mã nguồn sang cả 2 file: qtscrcpy_overlay.py và batchFileFastCalling/showxml001_qtscrcpy_overlay.py.

---

08:58 05/10/2026

Sửa lỗi triệt để hiện tượng giật rung layout và lỗi layered window (Layout Jitter & Layered Window Fixes):
- Khắc phục triệt để hiện tượng thanh điều khiển nổi bị giật rung liên tục (Jitter / Oscillation):
  + Nguyên nhân: Hàm sync_position() trước đây gọi self.adjustSize() vô điều kiện trong vòng lặp đồng bộ 50ms (track_qtscrcpy). Việc này ép buộc thanh Dock co về kích thước sizeHint (khoảng 507px) rồi ngay lập tức hàm setGeometry kéo dài ra theo chiều rộng cửa sổ QtScrcpy (khoảng 650px). Chu kỳ co giãn liên tục 20 lần/giây này gây ra xung đột kích thước, làm giao diện rung lắc dữ dội.
  + Giải pháp:
    * Loại bỏ hoàn toàn self.adjustSize() khỏi sync_position() và update_scan_ui_state(), chỉ lấy kích thước gợi ý sizeHint() để tính toán mà không gây thay đổi kích thước đột ngột.
    * Thêm điều kiện kiểm tra geo_changed trong track_qtscrcpy(): Chỉ kích hoạt sync_position() khi cửa sổ điện thoại thực sự di chuyển hoặc thay đổi kích thước, hoặc khi Dock chưa hiển thị.
    * Thêm bộ đệm kiểm tra chuỗi thiết bị trong set_device_name(): Chỉ cập nhật QLabel khi tên thiết bị thực sự thay đổi, tránh kích hoạt vẽ lại (repaint) 20 lần/giây khi đứng yên.
    * Khóa chiều cao cố định ổn định (dock_h), ngăn ngừa triệt để hiện tượng nhảy vị trí trên/dưới khi cửa sổ điện thoại ở gần mép thanh Taskbar Windows.
- Đồng bộ toàn bộ mã nguồn sang cả 2 file: qtscrcpy_overlay.py và batchFileFastCalling/showxml001_qtscrcpy_overlay.py.

---

08:48 05/10/2026

Sửa lỗi (Bug Fixes):
- Khắc phục lỗi 'UpdateLayeredWindowIndirect failed (The parameter is incorrect)':
  + Nguyên nhân: Hiệu ứng bóng đổ QGraphicsDropShadowEffect kết hợp cờ WA_TranslucentBackground tạo vùng dirty rect âm (-10, -7) vượt ngoài phạm vi bề mặt Windows GDI layered window.
  + Giải pháp: Loại bỏ QGraphicsDropShadowEffect khỏi thanh Dock và đặt lề nội bộ 0px, sử dụng viền Cyan neon sắc nét giúp loại bỏ triệt để lỗi và tối ưu hiệu năng vẽ giao diện.
- Khắc phục lỗi ứng dụng tự động đóng khi đóng cửa sổ Lệnh ADB hoặc khi Lưu cài đặt XML:
  + Nguyên nhân: Cơ chế mặc định quitOnLastWindowClosed của QApplication tự động thoát tiến trình khi một cửa sổ cấp cao (dialog/messagebox) đóng lại trong lúc cửa sổ TransparentOverlay đang ẩn (ẩn để không che màn hình điện thoại).
  + Giải pháp: Thiết lập app.setQuitOnLastWindowClosed(False) trong hàm main(), đảm bảo ứng dụng chỉ đóng khi người dùng chủ động bấm [⏻ Thoát] hoặc tắt tiến trình.
- Đồng bộ toàn bộ mã nguồn sang cả 2 file: qtscrcpy_overlay.py và batchFileFastCalling/showxml001_qtscrcpy_overlay.py.

---

08:40 05/10/2026

Cập nhật tính năng & Tái cấu trúc kiến trúc giao diện:
- Tách rời thanh điều khiển ra ngoài màn hình điện thoại (External Control Dock Architecture):
  + Giải phóng 100% không gian hiển thị trên màn hình điện thoại: Không còn bất kỳ thanh nút nào đè lên các hàng tab đáy, thanh điều hướng Android hay các nút Mua ngay / Nhập PIN.
  + Cửa sổ Dock điều khiển độc lập (ExternalControlDock):
    * Tự động bám dính ngay dưới mép đáy bên ngoài cửa sổ QtScrcpy và tự động căn giữa theo bề ngang (chiều rộng tối thiểu 460px).
    * Cơ chế chống va chạm Taskbar thông minh (tự động lật lên phía trên hoặc neo sát trên Taskbar khi cửa sổ điện thoại sát đáy màn hình máy tính).
    * Bố cục 2 tầng khoa học:
      - Tầng 1 (Hành động chính): [🔍 Soi XML] / [🔄 Quét lại], [❌ Tắt (ESC)], [💻 Lệnh ADB], [🎬 Macro], [🔴 Flow XML], [⚙️], [📥 Xuất XML], [📐 Chia lưới].
      - Tầng 2 (Bổ trợ & Trạng thái): Bộ lọc [Nút bấm, Ô nhập, Có chữ, Tất cả (x/y)] khi đang soi; Định danh thiết bị [● Phone-serial], thông báo trạng thái và nút [⏻ Thoát] khi ở chế độ thường.
  + Lớp phủ TransparentOverlay:
    * Khi không soi: Tự động ẩn (hide), giải phóng hoàn toàn chuột và phím cho QtScrcpy native responsiveness.
    * Khi bấm Soi XML hoặc chạy Macro/Flow: Tự động bật lên để vẽ bounding box và nhận diện thao tác.
- Đồng bộ toàn bộ mã nguồn sang cả 2 file: qtscrcpy_overlay.py và batchFileFastCalling/showxml001_qtscrcpy_overlay.py.
- Cập nhật tài liệu kỹ thuật trong README.md.

---

08:25 05/10/2026

Cập nhật tính năng:
- Bổ sung Bộ ghi chuỗi màn hình XML tự động (XML Flow Recorder) & Cửa sổ Cài đặt chuyên sâu (XmlRecorderSettingsDialog):
  + Nút [⚙️ Cài đặt] và [🔴 Flow XML] trên thanh công cụ đáy:
    * Cửa sổ Cài đặt XmlRecorderSettingsDialog:
      - Thư mục lưu trữ tùy chỉnh (mặc định %USERPROFILE%\Downloads\XML_Flows, nút duyệt thư mục, khôi phục mặc định).
      - Tùy chọn tự động tạo thư mục con theo phiên (flow_YYYYMMDD_HHMMSS).
      - Chu kỳ thăm dò polling interval (200 - 10000ms, mặc định 1000ms).
      - Độ trễ ổn định debounce delay sau click/phím (100 - 3000ms, mặc định 400ms).
      - 3 kỹ thuật nhận diện thay đổi: dumpsys window focus (Activity Focus ~50ms), vân tay cấu trúc XML MD5 + Jaccard similarity, hoặc kết hợp cả 2 kỹ thuật với bộ lọc ngưỡng tương đồng (Similarity Threshold mặc định 85%).
      - Tùy chọn kích hoạt kiểm tra ngay khi tương tác chuột/phím.
      - Tự động sinh tệp lược đồ luồng màn hình flow_map.json.
      - Giới hạn số màn hình tối đa (10 - 500 màn) và tự động mở thư mục khi kết thúc.
    * Luồng nền XmlFlowWatcherThread theo dõi liên tục, chụp snapshot XML tự động khi phát hiện màn hình thay đổi.
    * Hiển thị huy hiệu nhấp nháy [● FLOW REC (N màn)] ở góc trên và cập nhật trạng thái nút bấm [⏹ Dừng (N màn)].
- Đồng bộ toàn bộ mã nguồn sang cả 2 file: qtscrcpy_overlay.py và batchFileFastCalling/showxml001_qtscrcpy_overlay.py.
- Cập nhật tài liệu kỹ thuật trong README.md.

---

07:55 05/10/2026

Cập nhật tính năng:
- Bổ sung Bộ ghi & phát Macro thao tác (Action Sequence Recorder & Player):
  + Nút [🎬 Macro] màu tím neon trên thanh công cụ đáy và phím tắt F8.
  + Cửa sổ MacroManagerDialog:
    * Ghi macro chuỗi click và phím số (mã PIN 6 số, đăng nhập) theo thời gian thực.
    * Lưu trữ có cấu trúc các hồ sơ macro độc lập ra tệp macros.json.
    * Tùy chỉnh độ trễ mỗi bước (delay ms) an toàn (50 - 2000ms).
    * Phát lại macro tự động xuống điện thoại bằng phím F8 hoặc nút [▶ Phát].
    * Hiển thị huy hiệu nhấp nháy ● REC khi ghi và ▶ PLAY kèm vòng tròn sóng sáng quanh tọa độ click khi phát.
    * Nút [📋 Xuất code Python u2] tự động sinh mã nguồn kịch bản uiautomator2 hoàn chỉnh vào clipboard.
- Đồng bộ toàn bộ mã nguồn sang cả 2 file: qtscrcpy_overlay.py và batchFileFastCalling/showxml001_qtscrcpy_overlay.py.
- Cập nhật tài liệu kỹ thuật trong README.md.

---

07:22 05/10/2026

Cập nhật tính năng:
- Bổ sung thanh công cụ Bộ lọc phần tử giao diện (Element Filter Bar):
  + [✓] Nút bấm (Clickable)
  + [✓] Ô nhập liệu (Input/EditText)
  + [✓] Có chữ (Has Text)
  + [ Tất cả ] (Hiện toàn bộ layout thô)
  + Tự động lọc sạch các container FrameLayout/ViewGroup rỗng xếp chồng gây rối mắt.
  + Hiển thị tỷ lệ thời gian thực (ví dụ: 18/65 phần tử).
- Trợ lý viết Script tự động hóa (Automation Helper & Selector Generator):
  + Menu ngữ cảnh chuột phải thông minh khi click vào bất kỳ phần tử nào:
    * 📐 Chia lưới bàn phím ảo (Word 4x3)
    * 📋 Copy uiautomator2 selector: d(resourceId=...), d(text=...), d(description=...)
    * 📋 Copy XPath: //class[@resource-id=...]
    * 📍 Copy Tọa độ click: d.click(x, y)
    * ℹ️ Xem chi tiết thuộc tính XML đầy đủ thông số
  + Tự động copy vào clipboard hệ điều hành và thông báo trạng thái tức thì.
- Đồng bộ toàn bộ mã nguồn sang cả 2 file: qtscrcpy_overlay.py và batchFileFastCalling/showxml001_qtscrcpy_overlay.py.
- Cập nhật tài liệu kỹ thuật trong README.md.

---

07:00 05/10/2026

Cập nhật tính năng:
- Thêm nút [💻 Lệnh ADB] (phông màu xanh lá cmd hacker) ngay sau nút [Soi XML].
- Tích hợp cửa sổ dòng lệnh AdbCommandDialog phong cách Hacker Terminal:
  + Cơ chế cô lập thiết bị đích (Target Device Isolation): Tự động ép buộc cờ '-s <device_serial>' gắn với cửa sổ đang soi, dù người dùng gõ lệnh chung hay gõ '-s' của máy khác.
  + Tránh triệt để lỗi 'more than one device/emulator' khi cắm nhiều máy cùng lúc.
  + Bổ sung phím tắt nhanh F7, bộ nút thao tác nhanh (Home, Back, Power, Menu, wm size, IP Wi-Fi, Reboot) và duyệt lịch sử lệnh bằng phím Mũi tên Lên/Xuống.
- Đồng bộ toàn bộ mã nguồn đầy đủ sang cả 2 file: qtscrcpy_overlay.py và batchFileFastCalling/showxml001_qtscrcpy_overlay.py.
- Bổ sung tài liệu cơ chế cô lập thiết bị và cập nhật README.md.

---

19:34 02/10/2026

Upload First Commit Tools

To Do Next:
- Thêm ảnh minh họa cho README
- Thêm chức năng log lại những gì đã bấm, số chẳng hạn
- Hướng dẫn add nhanh vào batch file, system32 gọi tool nhanh khi cần
