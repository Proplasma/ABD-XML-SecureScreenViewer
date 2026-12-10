"""
========================================================================================
DỰ ÁN: TRỢ LÝ OVERLAY TRONG SUỐT CHO QTSCRCPY (BYPASS FLAG_SECURE QUA UIAUTOMATOR2)
========================================================================================
Tính năng nổi bật:
  1. Window Tracking thông minh:
     - Tự động nhận diện chính xác cửa sổ chia sẻ màn hình điện thoại từ QtScrcpy
       (tiêu đề dạng 'Phone-<serial>', VD: 'Phone-R3CT104B80P').
     - Không bao giờ dính nhầm vào trình duyệt (Thorium/Chrome/Edge) hay File Explorer.
  2. Bật / Tắt thủ công (Manual Toggle):
     - Click chuột vào các phím số hoặc phần tử KHÔNG tự tắt Overlay.
     - Cho phép bấm liên tiếp mã PIN 6 số (1 2 3 4 5 6) mượt mà.
     - Nút [❌ Tắt XML (ESC)] và phím ESC để tắt thủ công; phím F5 để quét lại.
  3. Giao diện & Màu sắc:
     - Bounding Box màu Cyan (Xanh lơ sáng).
     - Khu vực ô nhập liệu (EditText, pinEntry, password) hiển thị màu Tím Neon (Purple)
       kèm biểu tượng con trỏ chữ (I-Beam Cursor) nhấp nháy chậm trực quan.
  4. Nút Thoát Ứng Dụng ngay dưới thanh hiển thị:
     - Nút [⏻ Thoát ứng dụng] màu đỏ nằm ngay dưới thanh công cụ chính, cho phép thoát
       hoàn toàn tiến trình Python bất kỳ lúc nào (kể cả khi tắt chế độ soi XML).
  5. Tính năng CHIA LƯỚI KÉO THẢ (Word-style Grid Table Creator):
     - Dành cho các bàn phím bảo mật không thể soi bằng XML (như ShopeePay, ngân hàng).
     - Chỉ cần chuột phải vào khung (hoặc bấm [📐 Chia lưới]), một bảng kéo thả số dòng
       số cột thân thiện như trên Microsoft Word sẽ hiện ra.
     - Tự động chia khung lớn thành lưới các phím bấm ảo (VD: 4 hàng × 3 cột chuẩn bàn
       phím số điện thoại 1..9, 0, Xóa).
     - Click vào từng ô hoặc bấm phím số 0-9 / Backspace trên bàn phím máy tính sẽ tự động
       gửi click chính xác vào tâm của ô đó trên điện thoại!
========================================================================================
"""

import sys
import os
import json
import hashlib
import io
import re
import time
import subprocess
import xml.etree.ElementTree as ET
from threading import Thread

# Chuyển console sang UTF-8 trên Windows để in tiếng Việt không lỗi charmap
if sys.platform.startswith("win"):
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    else:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

# ---------------------------------------------------------------------------
# 1. TÌM KIẾM VÀ CẤU HÌNH ĐƯỜNG DẪN ADB
# ---------------------------------------------------------------------------
def setup_adb_environment():
    """Tìm kiếm file thực thi adb.exe thật và bổ sung vào PATH."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(script_dir, "QtScrcpy-win-x64-v4.2.1", "adb.exe"),
        os.path.join(os.path.dirname(script_dir), "QtScrcpy-win-x64-v4.2.1", "adb.exe"),
        r"C:\Super App\QtScrcpy-win-x64-v3.3.3\adb.exe",
        os.path.join(script_dir, "adb.exe"),
        os.path.join(os.path.dirname(script_dir), "adb.exe"),
    ]
    for c in candidates:
        if os.path.isfile(c):
            adb_dir = os.path.dirname(c)
            if adb_dir not in os.environ.get("PATH", ""):
                os.environ["PATH"] = adb_dir + os.path.pathsep + os.environ.get("PATH", "")
            return c

    for p in os.environ.get("PATH", "").split(os.path.pathsep):
        c = os.path.join(p, "adb.exe")
        if os.path.isfile(c):
            return c
    return None

REAL_ADB_PATH = setup_adb_environment()

def get_connected_serials():
    """Lấy danh sách serial các thiết bị Android đang kết nối qua ADB."""
    try:
        adb_bin = REAL_ADB_PATH or "adb"
        res = subprocess.run([adb_bin, "devices"], capture_output=True, text=True, timeout=2)
        serials = []
        for line in res.stdout.strip().splitlines()[1:]:
            parts = line.split()
            if len(parts) >= 2 and parts[1] == "device":
                serials.append(parts[0])
        return serials
    except Exception:
        return []

# ---------------------------------------------------------------------------
# 2. HỖ TRỢ ĐA NỀN TẢNG QT (PyQt5 / PySide6)
# ---------------------------------------------------------------------------
try:
    from PyQt5.QtWidgets import (
        QApplication, QWidget, QPushButton, QLabel, QHBoxLayout, QVBoxLayout,
        QGraphicsDropShadowEffect, QFrame, QLayout, QDialog, QLineEdit, QPlainTextEdit,
        QMenu, QCheckBox,
        QMenu, QAction, QCheckBox, QSpinBox, QListWidget, QListWidgetItem, QComboBox, QMessageBox,
        QFileDialog, QRadioButton, QButtonGroup, QGroupBox
    )
    from PyQt5.QtCore import Qt, QTimer, QRect, QPoint, pyqtSignal as Signal, QThread
    from PyQt5.QtGui import QPainter, QColor, QPen, QFont, QBrush, QRegion, QCursor
    QT_BACKEND = "PyQt5"
except ImportError:
    from PySide6.QtWidgets import (
        QApplication, QWidget, QPushButton, QLabel, QHBoxLayout, QVBoxLayout,
        QGraphicsDropShadowEffect, QFrame, QLayout, QDialog, QLineEdit, QPlainTextEdit
    )
    from PySide6.QtCore import Qt, QTimer, QRect, QPoint, Signal, QThread
    from PySide6.QtGui import QAction, QPainter, QColor, QPen, QFont, QBrush, QRegion, QCursor
    QT_BACKEND = "PySide6"

# ---------------------------------------------------------------------------
# 3. HỖ TRỢ WINDOWS API
# ---------------------------------------------------------------------------
try:
    import win32gui
    import win32con
    HAVE_WIN32GUI = True
except ImportError:
    HAVE_WIN32GUI = False

import ctypes
from ctypes import wintypes

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

# Gắn kết thread với desktop "default" ngay từ đầu trước khi tạo bất kỳ cửa sổ nào
try:
    _h_desk_init = user32.OpenDesktopW("default", 0, False, 0x01FF)
    if _h_desk_init:
        user32.SetThreadDesktop(_h_desk_init)
except Exception:
    pass

# ---------------------------------------------------------------------------
# 4. KẾT NỐI UIAUTOMATOR2
# ---------------------------------------------------------------------------
try:
    import uiautomator2 as u2
    HAVE_U2 = True
except ImportError:
    HAVE_U2 = False

# Chuẩn bàn phím 4x3 cổ điển trên điện thoại (Hàng x Cột)
KEYPAD_LABELS_4X3 = [
    ["1", "2", "3"],
    ["4", "5", "6"],
    ["7", "8", "9"],
    ["",  "0", "⌫"]
]


# ===========================================================================
# CƠ CHẾ WINDOW TRACKING THÔNG MINH (CHÍNH XÁC VÀO CỬA SỔ PHONE QTSCRCPY)
# ===========================================================================

def get_process_name_by_pid(pid):
    """Lấy tên file thực thi của một Process ID."""
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    h_proc = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if h_proc:
        try:
            buf = ctypes.create_unicode_buffer(1024)
            size = wintypes.DWORD(1024)
            if kernel32.QueryFullProcessImageNameW(h_proc, 0, buf, ctypes.byref(size)):
                return os.path.basename(buf.value).lower()
        finally:
            kernel32.CloseHandle(h_proc)
    return ""


_DESKTOP_ATTACHED = False
def ensure_desktop_attached():
    global _DESKTOP_ATTACHED
    if not _DESKTOP_ATTACHED:
        try:
            h_desk = user32.OpenDesktopW("default", 0, False, 0x01FF)
            if h_desk:
                user32.SetThreadDesktop(h_desk)
                _DESKTOP_ATTACHED = True
        except Exception:
            pass


def find_target_window(title_keyword="QtScrcpy", serial=None):
    """
    Tìm handle (HWND) chính xác của cửa sổ chia sẻ màn hình điện thoại từ QtScrcpy.
    """
    candidates = []

    def evaluate_window(hwnd):
        if not user32.IsWindowVisible(hwnd):
            return

        title_len = user32.GetWindowTextLengthW(hwnd)
        if title_len == 0:
            return
        tbuff = ctypes.create_unicode_buffer(title_len + 1)
        user32.GetWindowTextW(hwnd, tbuff, title_len + 1)
        title = tbuff.value

        cbuff = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, cbuff, 256)
        cls_name = cbuff.value

        # Bỏ qua thanh công cụ dọc của QtScrcpy (Tool)
        if "tool" in cls_name.lower() or title.lower() == "tool":
            return

        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        pname = get_process_name_by_pid(pid.value)

        # Chặn các ứng dụng trình duyệt hoặc file explorer không liên quan
        ignored_procs = ["explorer.exe", "thorium.exe", "chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "code.exe", "antigravity.exe"]
        if pname in ignored_procs:
            return

        is_iconic = user32.IsIconic(hwnd)
        score = 0
        is_scrcpy_proc = any(k in pname for k in ["scrcpy", "qtscrcpy"])

        if is_scrcpy_proc:
            score += 100
            if serial and serial.lower() in title.lower():
                score += 90
            if title.lower().startswith("phone-"):
                score += 70
            elif title.lower() != "qtscrcpy":
                score += 30
            else:
                score += 10
            if not is_iconic:
                score += 50
        else:
            if title.lower().startswith("phone-"):
                score += 60
            elif title_keyword and title_keyword.lower() not in ["qtscrcpy", "scrcpy"]:
                if title_keyword.lower() in title.lower():
                    score += 20
            if not is_iconic:
                score += 10

        if score > 0:
            candidates.append((score, hwnd, title))

    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def enum_cb(hwnd, _):
        evaluate_window(hwnd)
        return True

    if _h_desk_init:
        user32.EnumDesktopWindows(_h_desk_init, WNDENUMPROC(enum_cb), 0)
    else:
        user32.EnumWindows(WNDENUMPROC(enum_cb), 0)

    if not candidates:
        return None, None

    candidates.sort(key=lambda x: x[0], reverse=True)
    best_candidate = candidates[0]
    return best_candidate[1], best_candidate[2]


def get_client_rect_screen(hwnd):
    """Lấy tọa độ tuyệt đối của vùng hiển thị video QtScrcpy."""
    if not hwnd:
        return None

    ensure_desktop_attached()

    if user32.IsIconic(hwnd) or not user32.IsWindowVisible(hwnd):
        return None

    rect = wintypes.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(rect))
    pt = wintypes.POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(pt))
    return pt.x, pt.y, rect.right, rect.bottom


# ===========================================================================
# LUỒNG PHỤ (QThread): QUÉT VÀ PHÂN TÍCH XML TRÁNH TREO GUI
# ===========================================================================

class XMLScannerWorker(QThread):
    scan_success = Signal(list, int, int)
    scan_failed = Signal(str)

    def __init__(self, device, demo=False):
        super().__init__()
        self.device = device
        self.demo = demo

    def run(self):
        try:
            if self.demo:
                time.sleep(0.2)
                phone_w, phone_h = 1080, 2400
                xml_text = """<hierarchy rotation="0">
                  <node class="android.widget.FrameLayout" bounds="[0,0][1080,2400]">
                    <node class="android.widget.TextView" text="Nhập Mật khẩu ShopeePay" bounds="[60,300][980,420]" />
                    <node class="android.widget.EditText" resource-id="com.shopee:id/payment_password_field" text="••" desc="Ô nhập mã PIN" bounds="[130,520][950,670]" focused="true" password="true" />
                    <node class="android.view.View" resource-id="keyboard_number_view" bounds="[60,1100][1020,2100]" text="" desc="Bàn phím bảo mật ShopeePay" clickable="true" />
                    <node class="android.widget.TextView" resource-id="key1" text="1" bounds="[180,1200][360,1360]" clickable="true" />
                    <node class="android.widget.TextView" resource-id="key2" text="2" bounds="[450,1200][630,1360]" clickable="true" />
                    <node class="android.widget.TextView" resource-id="key3" text="3" bounds="[720,1200][900,1360]" clickable="true" />
                    <node class="android.widget.TextView" resource-id="delete_button" text="XÓA" bounds="[720,1850][900,2020]" clickable="true" />
                  </node>
                </hierarchy>"""
            else:
                if not self.device:
                    self.scan_failed.emit("Chưa kết nối được thiết bị Android qua ADB!")
                    return

                phone_w, phone_h = 1080, 2400
                try:
                    window_size = self.device.window_size()
                    phone_w, phone_h = window_size[0], window_size[1]
                except Exception:
                    pass

                xml_text = self.device.dump_hierarchy()
                if not xml_text:
                    self.scan_failed.emit("Không lấy được dữ liệu XML từ điện thoại!")
                    return

            root = ET.fromstring(xml_text.encode("utf-8"))

            # Quét tìm không gian tọa độ thực của XML từ node gốc [0,0][W,H]
            max_w, max_h = 0, 0
            for node in root.iter():
                bounds_str = node.attrib.get("bounds", "")
                if bounds_str:
                    coords = list(map(int, re.findall(r"\d+", bounds_str)))
                    if len(coords) >= 4 and coords[0] == 0 and coords[1] == 0:
                        if coords[2] > max_w:
                            max_w = coords[2]
                        if coords[3] > max_h:
                            max_h = coords[3]

            if max_w > 100 and max_h > 100:
                phone_w = max_w
                phone_h = max_h

            elements = []

            for node in root.iter():
                bounds_str = node.attrib.get("bounds", "")
                if not bounds_str:
                    continue

                coords = re.findall(r"\d+", bounds_str)
                if len(coords) < 4:
                    continue

                x1, y1, x2, y2 = map(int, coords[:4])
                bw = x2 - x1
                bh = y2 - y1

                if bw <= 0 or bh <= 0:
                    continue

                clickable = node.attrib.get("clickable", "false").lower() == "true"
                text = node.attrib.get("text", "").strip()
                desc = node.attrib.get("content-desc", "").strip()
                res_id = node.attrib.get("resource-id", "").strip()
                cls_name = node.attrib.get("class", "").strip()
                focused = node.attrib.get("focused", "false").lower() == "true"
                is_password = node.attrib.get("password", "false").lower() == "true"

                is_input = (
                    "edittext" in cls_name.lower()
                    or "textinput" in cls_name.lower()
                    or "autocomplete" in cls_name.lower()
                    or is_password
                    or focused
                    or any(k in res_id.lower() for k in ["pin", "password", "edt", "edit", "input", "search", "otp"])
                )

                area = bw * bh
                is_full_screen = (bw >= phone_w and bh >= phone_h)

                if (clickable or text or desc or res_id or is_input) and not (is_full_screen and not text and not desc):
                    short_id = res_id.split("/")[-1] if "/" in res_id else res_id
                    display_label = text or desc or short_id or cls_name.split(".")[-1]

                    elements.append({
                        "x1": x1,
                        "y1": y1,
                        "x2": x2,
                        "y2": y2,
                        "width": bw,
                        "height": bh,
                        "area": area,
                        "center_x": (x1 + x2) // 2,
                        "center_y": (y1 + y2) // 2,
                        "clickable": clickable,
                        "text": text,
                        "desc": desc,
                        "res_id": res_id,
                        "short_id": short_id,
                        "label": display_label,
                        "class": cls_name,
                        "is_input": is_input,
                        "focused": focused,
                        "password": is_password,
                    })

            self.scan_success.emit(elements, phone_w, phone_h)

        except Exception as e:
            self.scan_failed.emit(f"Lỗi khi quét XML: {str(e)}")


# ===========================================================================
# TIỆN ÍCH CHIA LƯỚI BẢNG PHONG CÁCH WORD (WORD-STYLE TABLE GRID PICKER)
# ===========================================================================

class GridMatrixWidget(QWidget):
    """
    Ma trận các ô vuông tương tác: Cho phép rê chuột / kéo thả
    chọn số dòng và số cột y hệt giao diện chèn Bảng trên Microsoft Word.
    """
    grid_hovered = Signal(int, int)
    grid_picked = Signal(int, int)

    def __init__(self, max_rows=6, max_cols=5, parent=None):
        super().__init__(parent)
        self.max_rows = max_rows
        self.max_cols = max_cols
        self.cell_size = 25
        self.gap = 4
        self.margin = 6
        self.cur_r = 4
        self.cur_c = 3
        self.setMouseTracking(True)
        w = self.margin * 2 + self.max_cols * (self.cell_size + self.gap) - self.gap
        h = self.margin * 2 + self.max_rows * (self.cell_size + self.gap) - self.gap
        self.setFixedSize(w, h)

    def _update_selection_from_pos(self, pos):
        c = (pos.x() - self.margin) // (self.cell_size + self.gap)
        r = (pos.y() - self.margin) // (self.cell_size + self.gap)
        c = max(0, min(self.max_cols - 1, c))
        r = max(0, min(self.max_rows - 1, r))
        if r + 1 != self.cur_r or c + 1 != self.cur_c:
            self.cur_r = r + 1
            self.cur_c = c + 1
            self.grid_hovered.emit(self.cur_r, self.cur_c)
            self.update()

    def mouseMoveEvent(self, event):
        self._update_selection_from_pos(event.pos())

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._update_selection_from_pos(event.pos())
            self.grid_picked.emit(self.cur_r, self.cur_c)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        for r in range(self.max_rows):
            for c in range(self.max_cols):
                x = self.margin + c * (self.cell_size + self.gap)
                y = self.margin + r * (self.cell_size + self.gap)
                rect = QRect(x, y, self.cell_size, self.cell_size)

                is_selected = (r < self.cur_r and c < self.cur_c)
                if is_selected:
                    # Các ô được chọn: Màu Cyan sáng với viền trắng
                    painter.setPen(QPen(QColor(255, 255, 255), 1.5))
                    painter.setBrush(QColor(0, 229, 255, 210))
                else:
                    # Các ô chưa chọn: Nền xám mờ
                    painter.setPen(QPen(QColor(71, 85, 105, 140), 1))
                    painter.setBrush(QColor(30, 41, 59, 140))

                painter.drawRoundedRect(rect, 4, 4)


        painter.end()


class WordTablePickerPopup(QFrame):
    """
    Cửa sổ Popup phong cách Microsoft Word để kéo thả chia lưới:
      - Ma trận trực quan để rê chuột chọn số hàng x số cột.
      - Nút chọn nhanh chuẩn bàn phím số (4x3) cho mã PIN.
      - Nút xóa lưới để trả lại khung bình thường.
    """
    grid_selected = Signal(int, int)

    def __init__(self, target_elem_label="Khung", parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.Popup | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, False)
        self.setObjectName("TablePickerPopup")
        self.setStyleSheet("""
            #TablePickerPopup {
                background-color: #0F172A;
                border: 2px solid #00F0FF;
                border-radius: 10px;
            }
            QLabel {
                color: #F8FAFC;
                font-family: 'Segoe UI', Tahoma, sans-serif;
            }
            QPushButton {
                background-color: #1E293B;
                color: #38BDF8;
                border: 1px solid #334155;
                border-radius: 5px;
                padding: 5px 9px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #0284C7;
                color: #FFFFFF;
                border-color: #00F0FF;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        # Tiêu đề
        lbl_head = target_elem_label[:22] + ("..." if len(target_elem_label) > 22 else "")
        title_lbl = QLabel(f"📐 Chia lưới: {lbl_head}", self)
        title_lbl.setStyleSheet("font-size: 12px; font-weight: bold; color: #00F0FF;")
        layout.addWidget(title_lbl)

        # Nhãn động hiển thị kích thước
        self.size_lbl = QLabel("4 × 3 (4 hàng × 3 cột) - Bàn phím số PIN", self)
        self.size_lbl.setStyleSheet("font-size: 11px; color: #38BDF8; font-weight: bold;")
        layout.addWidget(self.size_lbl)

        # Ma trận kéo thả phong cách Word
        self.matrix = GridMatrixWidget(max_rows=6, max_cols=5, parent=self)
        self.matrix.grid_hovered.connect(self._on_grid_hovered)
        self.matrix.grid_picked.connect(self._on_grid_picked)
        layout.addWidget(self.matrix, 0, Qt.AlignCenter)

        # Các nút bấm chọn nhanh
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(6)

        btn_4x3 = QPushButton("4 × 3 (PIN)", self)
        btn_4x3.setToolTip("Chuẩn 10 phím số + phím Xóa điện thoại")
        btn_4x3.clicked.connect(lambda: self._on_grid_picked(4, 3))
        btn_layout.addWidget(btn_4x3)

        btn_3x3 = QPushButton("3 × 3", self)
        btn_3x3.clicked.connect(lambda: self._on_grid_picked(3, 3))
        btn_layout.addWidget(btn_3x3)

        btn_clear = QPushButton("🗑 Xóa lưới", self)
        btn_clear.setStyleSheet("color: #EF4444; border-color: #7F1D1D;")
        btn_clear.clicked.connect(lambda: self._on_grid_picked(0, 0))
        btn_layout.addWidget(btn_clear)

        layout.addLayout(btn_layout)

    def _on_grid_hovered(self, r, c):
        hint = " - Bàn phím số PIN" if (r == 4 and c == 3) else ""
        self.size_lbl.setText(f"{r} × {c} ({r} hàng × {c} cột){hint}")

    def _on_grid_picked(self, r, c):
        self.grid_selected.emit(r, c)
        self.close()


# ===========================================================================
# CỬA SỔ DÒNG LỆNH ADB NHANH (HACKER TERMINAL - CƠ CHẾ CÔ LẬP THIẾT BỊ ĐÍCH)
# ===========================================================================

class CommandLineEdit(QLineEdit):
    """Ô nhập lệnh hỗ trợ duyệt lịch sử phím Mũi tên Lên / Xuống như terminal thật."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.history = []
        self.history_index = -1

    def add_history(self, cmd):
        cmd = cmd.strip()
        if not cmd:
            return
        if not self.history or self.history[-1] != cmd:
            self.history.append(cmd)
        self.history_index = len(self.history)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Up:
            if self.history:
                if self.history_index > 0:
                    self.history_index -= 1
                elif self.history_index == -1:
                    self.history_index = len(self.history) - 1
                self.setText(self.history[self.history_index])
            return
        elif event.key() == Qt.Key_Down:
            if self.history:
                if self.history_index < len(self.history) - 1:
                    self.history_index += 1
                    self.setText(self.history[self.history_index])
                else:
                    self.history_index = len(self.history)
                    self.clear()
            return
        super().keyPressEvent(event)


class AdbCommandWorker(QThread):
    """Luồng ngầm chạy lệnh ADB không làm đơ giao diện người dùng."""
    output_received = Signal(str, bool)   # (text, is_error)
    finished_code = Signal(int)           # returncode

    def __init__(self, cmd_args, demo_mode=False, demo_serial=""):
        super().__init__()
        self.cmd_args = cmd_args
        self.demo_mode = demo_mode
        self.demo_serial = demo_serial

    def run(self):
        if self.demo_mode:
            time.sleep(0.12)
            cmd_joined = " ".join(self.cmd_args)
            if "keyevent" in cmd_joined:
                out = f"[Demo {self.demo_serial}] Gửi keyevent thành công: {cmd_joined}"
            elif "getprop" in cmd_joined:
                out = f"[Demo {self.demo_serial}] [ro.product.model]: SM-S908N"
            elif "wm size" in cmd_joined:
                out = f"Physical size: 1080x2400"
            elif "devices" in cmd_joined:
                out = f"List of devices attached\n{self.demo_serial}\tdevice"
            else:
                out = f"[Demo {self.demo_serial}] Lệnh đã thực thi giả lập thành công (mã 0)."
            self.output_received.emit(out, False)
            self.finished_code.emit(0)
            return

        try:
            creationflags = 0
            if sys.platform.startswith("win"):
                creationflags = subprocess.CREATE_NO_WINDOW

            proc = subprocess.Popen(
                self.cmd_args,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=creationflags
            )
            stdout, stderr = proc.communicate(timeout=25)
            if stdout:
                self.output_received.emit(stdout.rstrip(), False)
            if stderr:
                self.output_received.emit(stderr.rstrip(), True)
            self.finished_code.emit(proc.returncode)
        except subprocess.TimeoutExpired:
            proc.kill()
            self.output_received.emit("❌ Lệnh vượt quá thời gian chờ (Timeout 25s) và đã bị ngắt!", True)
            self.finished_code.emit(-1)
        except Exception as e:
            self.output_received.emit(f"❌ Lỗi thực thi subprocess: {str(e)}", True)
            self.finished_code.emit(-1)


class AdbCommandDialog(QDialog):
    """
    Cửa sổ nhỏ dòng lệnh ADB nhanh phong cách Hacker CMD:
    - Giao diện phông chữ Consolas màu xanh lá cây ma trận neon trên nền đen.
    - CƠ CHẾ CÔ LẬP THIẾT BỊ: Cho dù người dùng gõ lệnh chung (shell ...) hay
      vô tình truyền -s <thiết bị khác>, hệ thống luôn tự động ép buộc chạy
      duy nhất trên thiết bị mà cửa sổ Overlay này đang bám dính (-s device_serial).
    - Tránh triệt để lỗi 'more than one device/emulator' khi cắm đồng thời nhiều máy.
    - Cho phép gõ lệnh tự do, lưu lịch sử, và tích hợp các nút phím tắt nhanh.
    """
    def __init__(self, overlay=None, device_serial=None, demo_mode=False, parent=None):
        super().__init__(parent)
        self.overlay = overlay
        self.device_serial = device_serial or (overlay.device_serial if overlay else None)
        self.demo_mode = demo_mode
        self.worker = None

        self.setWindowTitle(self._build_window_title())
        self.resize(620, 440)
        self.setMinimumSize(480, 320)
        self.setWindowFlags(
            Qt.Window |
            Qt.WindowStaysOnTopHint |
            Qt.WindowCloseButtonHint |
            Qt.WindowMinMaxButtonsHint
        )

        self.setStyleSheet("""
            QDialog {
                background-color: #0A0E14;
                color: #22C55E;
                font-family: 'Consolas', 'Courier New', monospace;
            }
            QLabel {
                color: #4ADE80;
                font-family: 'Consolas', 'Courier New', monospace;
            }
            QPlainTextEdit {
                background-color: #06090E;
                color: #4ADE80;
                border: 1px solid #1E293B;
                border-radius: 6px;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
                padding: 6px;
                selection-background-color: #047857;
            }
            QLineEdit {
                background-color: #0F172A;
                color: #86EFAC;
                border: 1px solid #059669;
                border-radius: 5px;
                padding: 6px 10px;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
            }
            QLineEdit:focus {
                border: 1px solid #22C55E;
                background-color: #111827;
            }
            QPushButton {
                background-color: #064E3B;
                color: #86EFAC;
                border: 1px solid #059669;
                border-radius: 4px;
                padding: 5px 9px;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #047857;
                color: #FFFFFF;
                border-color: #10B981;
            }
            QPushButton:pressed {
                background-color: #065F46;
            }
            #BtnRun {
                background-color: #047857;
                color: #ECFDF5;
                border: 1px solid #10B981;
                padding: 6px 16px;
                font-size: 12px;
            }
            #BtnRun:hover {
                background-color: #059669;
            }
            #BtnClear {
                background-color: #1E293B;
                color: #94A3B8;
                border: 1px solid #334155;
            }
            #BtnClear:hover {
                background-color: #334155;
                color: #F1F5F9;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        # Thanh tiêu đề trạng thái khóa thiết bị
        self.lbl_device_header = QLabel(self)
        self.lbl_device_header.setStyleSheet("""
            background-color: #0F2318;
            color: #34D399;
            border: 1px solid #059669;
            border-radius: 5px;
            padding: 6px 10px;
            font-size: 11px;
            font-weight: bold;
        """)
        layout.addWidget(self.lbl_device_header)
        self._refresh_header_text()

        # Màn hình hiển thị kết quả dòng lệnh
        self.txt_output = QPlainTextEdit(self)
        self.txt_output.setReadOnly(True)
        layout.addWidget(self.txt_output)

        # Khối các nút lệnh nhanh phổ biến
        quick_layout = QHBoxLayout()
        quick_layout.setSpacing(6)

        lbl_quick = QLabel("⚡ Nhanh:", self)
        lbl_quick.setStyleSheet("color: #6EE7B7; font-size: 11px;")
        quick_layout.addWidget(lbl_quick)

        actions = [
            ("Home", "shell input keyevent 3"),
            ("Back", "shell input keyevent 4"),
            ("Power", "shell input keyevent 26"),
            ("Menu", "shell input keyevent 187"),
            ("Kích thước", "shell wm size"),
            ("IP Wi-Fi", "shell ip route"),
        ]

        for name, cmd in actions:
            btn = QPushButton(name, self)
            btn.setToolTip(f"Chạy nhanh: {cmd}")
            btn.clicked.connect(lambda checked, c=cmd: self.run_quick_command(c))
            quick_layout.addWidget(btn)

        quick_layout.addStretch()

        btn_clear = QPushButton("🗑 Xóa log", self)
        btn_clear.setObjectName("BtnClear")
        btn_clear.clicked.connect(self.clear_output)
        quick_layout.addWidget(btn_clear)

        layout.addLayout(quick_layout)

        # Thanh nhập lệnh và nút Chạy
        input_layout = QHBoxLayout()
        input_layout.setSpacing(6)

        self.lbl_prompt = QLabel("adb >", self)
        self.lbl_prompt.setStyleSheet("color: #22C55E; font-weight: bold; font-size: 12px;")
        input_layout.addWidget(self.lbl_prompt)

        self.input_cmd = CommandLineEdit(self)
        self.input_cmd.setPlaceholderText("Nhập lệnh (VD: shell input keyevent 3, shell getprop ro.product.model...)")
        self.input_cmd.returnPressed.connect(self.on_execute_clicked)
        input_layout.addWidget(self.input_cmd)

        self.btn_run = QPushButton("Chạy (Enter)", self)
        self.btn_run.setObjectName("BtnRun")
        self.btn_run.setCursor(Qt.PointingHandCursor)
        self.btn_run.clicked.connect(self.on_execute_clicked)
        input_layout.addWidget(self.btn_run)

        layout.addLayout(input_layout)

        # Dòng hướng dẫn phím tắt phía dưới
        lbl_hint = QLabel("💡 Tự động khóa đích theo cửa sổ này. Hỗ trợ phím Mũi tên Lên/Xuống để xem lại lịch sử lệnh.", self)
        lbl_hint.setStyleSheet("color: #64748B; font-size: 10px;")
        layout.addWidget(lbl_hint)

        # Tin nhắn khởi động
        self._append_system_log(f"Đã mở ADB Terminal cho thiết bị: {self.get_current_serial_display()}")
        self._append_system_log("Mọi lệnh thực thi tại đây sẽ được tự động gắn '-s <serial>' để không gây xung đột đa thiết bị.")

    def _build_window_title(self):
        return f"ADB Terminal - [{self.get_current_serial_display()}]"

    def get_current_serial_display(self):
        if self.demo_mode:
            return "Demo Device 1080x2400"
        if self.device_serial:
            return f"Phone-{self.device_serial}"
        if self.overlay and self.overlay.device_serial:
            return f"Phone-{self.overlay.device_serial}"
        return "Tự động phát hiện"

    def update_device_serial(self, new_serial):
        """Cập nhật serial khi cửa sổ mục tiêu chuyển sang thiết bị khác."""
        if new_serial and new_serial != self.device_serial:
            self.device_serial = new_serial
            self.setWindowTitle(self._build_window_title())
            self._refresh_header_text()
            self._append_system_log(f"Đã chuyển mục tiêu sang thiết bị: {self.get_current_serial_display()}")

    def _refresh_header_text(self):
        serial_str = self.device_serial or (self.overlay.device_serial if self.overlay else None)
        if self.demo_mode:
            self.lbl_device_header.setText("🔒 CHẾ ĐỘ DEMO | Mục tiêu: Mô phỏng thiết bị [Phone-R3CT104B80P]")
        elif serial_str:
            self.lbl_device_header.setText(f"🔒 ĐÃ KHÓA THIẾT BỊ ĐÍCH: [{serial_str}] | Mọi lệnh chỉ áp dụng cho máy này")
        else:
            self.lbl_device_header.setText("⚠️ Chưa nhận diện được Serial cụ thể | Sẽ áp dụng cho thiết bị mặc định")

    def clear_output(self):
        self.txt_output.clear()

    def _append_system_log(self, text):
        now = time.strftime("%H:%M:%S")
        self.txt_output.appendPlainText(f"[{now}] ℹ️ {text}")
        self._scroll_to_bottom()

    def _append_command_log(self, cmd_display):
        now = time.strftime("%H:%M:%S")
        self.txt_output.appendPlainText(f"\n[{now}] $ {cmd_display}")
        self._scroll_to_bottom()

    def _append_output_log(self, text, is_error=False):
        if is_error:
            self.txt_output.appendPlainText(f"[LỖI] {text}")
        else:
            self.txt_output.appendPlainText(text)
        self._scroll_to_bottom()

    def _scroll_to_bottom(self):
        sb = self.txt_output.verticalScrollBar()
        if sb:
            sb.setValue(sb.maximum())

    def run_quick_command(self, cmd_text):
        self.input_cmd.setText(cmd_text)
        self.on_execute_clicked()

    def on_execute_clicked(self):
        raw_cmd = self.input_cmd.text().strip()
        if not raw_cmd:
            return

        self.input_cmd.add_history(raw_cmd)
        self.execute_command_isolated(raw_cmd)

    def execute_command_isolated(self, raw_input):
        target_serial = self.device_serial or (self.overlay.device_serial if self.overlay else None)
        final_cmd, err = self._parse_and_build_command(raw_input, target_serial)
        if err:
            self._append_output_log(err, is_error=True)
            return

        display_str = " ".join(final_cmd)
        self._append_command_log(display_str)

        self.btn_run.setEnabled(False)
        self.btn_run.setText("⏳...")

        self.worker = AdbCommandWorker(
            final_cmd,
            demo_mode=self.demo_mode,
            demo_serial=str(target_serial or "DemoDevice")
        )
        self.worker.output_received.connect(self._append_output_log)
        self.worker.finished_code.connect(self._on_command_finished)
        self.worker.start()

    def _on_command_finished(self, code):
        self.btn_run.setEnabled(True)
        self.btn_run.setText("Chạy (Enter)")
        self.input_cmd.setFocus()

    def _parse_and_build_command(self, user_input_str, target_serial):
        """
        Thuật toán phân tích lệnh và ép buộc chỉ định thiết bị:
        - Tách chuỗi theo shlex để giữ nguyên dấu ngoặc nháy đơn/kép.
        - Bỏ qua tiền tố 'adb' hoặc 'adb.exe' nếu có.
        - Tự động lọc bỏ các cờ -s, -sSerial, --serial, --serial=... do người dùng gõ
          để KHÔNG BAO GIỜ bị gửi nhầm sang thiết bị khác!
        - Tự động gắn tiền tố: [adb_bin, "-s", target_serial] vào trước toàn bộ lệnh.
        """
        import shlex
        try:
            tokens = shlex.split(user_input_str, posix=False)
        except Exception:
            tokens = user_input_str.split()

        if not tokens:
            return None, "Vui lòng nhập lệnh hợp lệ."

        # Bỏ qua 'adb' / 'adb.exe' ở đầu
        if tokens[0].lower() in ["adb", "adb.exe"]:
            tokens = tokens[1:]

        cleaned = []
        i = 0
        while i < len(tokens):
            t = tokens[i]
            if t in ["-s", "--serial"]:
                i += 2  # Bỏ qua cờ -s và chuỗi serial đi kèm
                continue
            elif t.startswith("-s") and len(t) > 2:
                i += 1  # Bỏ qua dạng -sSerial
                continue
            elif t.startswith("--serial="):
                i += 1  # Bỏ qua dạng --serial=Serial
                continue
            else:
                cleaned.append(t)
                i += 1

        if not cleaned:
            return None, "Vui lòng nhập nội dung lệnh ADB (ví dụ: shell input keyevent 3)"

        adb_bin = REAL_ADB_PATH or "adb"
        if target_serial and not self.demo_mode:
            final_cmd = [adb_bin, "-s", str(target_serial)] + cleaned
        else:
            final_cmd = [adb_bin] + cleaned

        return final_cmd, None


# ===========================================================================
# BỘ LƯU TRỮ VÀ QUẢN LÝ MACRO (ACTION SEQUENCE RECORDER & PLAYER ENGINE)
# ===========================================================================

def get_macros_file_path():
    """Lấy đường dẫn tệp lưu trữ macros.json."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(script_dir, "macros.json")

def load_all_macros():
    """Tải toàn bộ macro đã lưu từ macros.json."""
    path = get_macros_file_path()
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception as e:
            print(f"[MACRO] Không thể đọc macros.json: {e}")
    return {}

def save_all_macros(macros_dict):
    """Lưu toàn bộ macro vào macros.json."""
    path = get_macros_file_path()
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(macros_dict, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"[MACRO LỖI] Không thể ghi macros.json: {e}")
        return False


class MacroPlaybackWorker(QThread):
    """Luồng nền phát lại chuỗi thao tác Macro."""
    step_started = Signal(int, int, dict)   # (step_idx, total_steps, step_dict)
    step_finished = Signal(int, int)        # (step_idx, total_steps)
    playback_done = Signal(bool, str)       # (success, message)

    def __init__(self, steps, device, target_serial, demo_mode=False, default_delay_ms=150):
        super().__init__()
        self.steps = steps
        self.device = device
        self.target_serial = target_serial
        self.demo_mode = demo_mode
        self.default_delay_ms = default_delay_ms
        self._is_cancelled = False

    def cancel(self):
        self._is_cancelled = True

    def run(self):
        total = len(self.steps)
        if total == 0:
            self.playback_done.emit(False, "Macro không có bước thao tác nào!")
            return

        adb_bin = REAL_ADB_PATH or "adb"

        for i, step in enumerate(self.steps):
            if self._is_cancelled:
                self.playback_done.emit(False, f"Đã dừng phát Macro tại bước {i}/{total}.")
                return

            self.step_started.emit(i, total, step)
            x = int(step.get("x", 0))
            y = int(step.get("y", 0))
            delay = float(step.get("delay_ms", self.default_delay_ms)) / 1000.0

            if self.demo_mode:
                time.sleep(0.08)
                print(f"[DEMO MACRO] Bước {i+1}/{total}: Click ({x}, {y}) - {step.get('label', '')}")
            else:
                try:
                    if self.device:
                        self.device.click(x, y)
                    else:
                        cmd = [adb_bin]
                        if self.target_serial:
                            cmd += ["-s", str(self.target_serial)]
                        cmd += ["shell", "input", "tap", str(x), str(y)]
                        subprocess.run(cmd, capture_output=True, timeout=5)
                except Exception as e:
                    print(f"[MACRO LỖI] Lỗi tại bước {i+1}: {e}")

            self.step_finished.emit(i, total)
            time.sleep(max(0.05, delay))

        self.playback_done.emit(True, f"Đã phát lại thành công toàn bộ {total} bước!")


class MacroManagerDialog(QDialog):
    """
    Cửa sổ Quản lý & Phát Macro thao tác (Action Sequence Recorder & Player):
    - Ghi lại chuỗi click / phím bấm (mã PIN, chuỗi thao tác lặp lại).
    - Lưu cấu hình macro ra file macros.json.
    - Phát lại chuỗi thao tác với thời gian trễ an toàn (delay ms).
    - Xuất chuỗi thao tác thành mã kịch bản Python uiautomator2 hoàn chỉnh.
    """
    def __init__(self, overlay=None, parent=None):
        super().__init__(parent)
        self.overlay = overlay
        self.setWindowTitle("🎬 Trình Quản Lý & Phát Macro (Action Sequence Recorder)")
        self.resize(650, 530)
        self.setMinimumSize(540, 430)
        self.setWindowFlags(
            Qt.Window |
            Qt.WindowStaysOnTopHint |
            Qt.WindowCloseButtonHint |
            Qt.WindowMinMaxButtonsHint
        )

        self.setStyleSheet("""
            QDialog {
                background-color: #0A0E17;
                color: #F8FAFC;
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            }
            QFrame#SectionBox {
                background-color: #0F172A;
                border: 1px solid #334155;
                border-radius: 8px;
            }
            QLabel {
                color: #CBD5E1;
                font-size: 11px;
            }
            QLineEdit, QSpinBox {
                background-color: #1E293B;
                color: #38BDF8;
                border: 1px solid #475569;
                border-radius: 5px;
                padding: 5px 8px;
                font-size: 11px;
                font-weight: bold;
            }
            QLineEdit:focus, QSpinBox:focus {
                border-color: #00F0FF;
            }
            QComboBox {
                background-color: #1E293B;
                color: #F8FAFC;
                border: 1px solid #475569;
                border-radius: 5px;
                padding: 5px 8px;
                font-size: 11px;
                font-weight: bold;
            }
            QListWidget {
                background-color: #06090E;
                color: #A7F3D0;
                border: 1px solid #1E293B;
                border-radius: 6px;
                font-family: 'Consolas', monospace;
                font-size: 11px;
                padding: 6px;
            }
            QListWidget::item {
                padding: 4px;
                border-radius: 4px;
            }
            QListWidget::item:selected {
                background-color: #0284C7;
                color: #FFFFFF;
            }
            QPushButton {
                background-color: #1E293B;
                color: #F8FAFC;
                border: 1px solid #475569;
                border-radius: 5px;
                padding: 6px 12px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #334155;
                border-color: #94A3B8;
            }
            #BtnRecordStart {
                background-color: #991B1B;
                color: #FEE2E2;
                border: 1px solid #EF4444;
            }
            #BtnRecordStart:hover {
                background-color: #DC2626;
            }
            #BtnRecordStop {
                background-color: #EA580C;
                color: #FFFFFF;
                border: 1px solid #F97316;
            }
            #BtnPlay {
                background-color: #065F46;
                color: #ECFDF5;
                border: 1px solid #10B981;
            }
            #BtnPlay:hover {
                background-color: #059669;
            }
            #BtnStopPlay {
                background-color: #475569;
                color: #FFFFFF;
            }
            #BtnPythonExport {
                background-color: #4C1D95;
                color: #EDE9FE;
                border: 1px solid #8B5CF6;
            }
            #BtnPythonExport:hover {
                background-color: #6D28D9;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        # Header
        header = QLabel("🎬 BỘ GHI & PHÁT MACRO THAO TÁC (ACTION SEQUENCE RECORDER)", self)
        header.setStyleSheet("font-size: 13px; font-weight: bold; color: #38BDF8;")
        layout.addWidget(header)

        # 1. KHỐI GHI MACRO MỚI
        rec_box = QFrame(self)
        rec_box.setObjectName("SectionBox")
        rec_layout = QVBoxLayout(rec_box)
        rec_layout.setContentsMargins(10, 8, 10, 8)
        rec_layout.setSpacing(8)

        lbl_rec_title = QLabel("⏺ 1. Ghi Macro mới (Bấm các phím số hoặc nút trên màn hình để lưu chuỗi)", rec_box)
        lbl_rec_title.setStyleSheet("font-weight: bold; color: #F43F5E;")
        rec_layout.addWidget(lbl_rec_title)

        rec_input_row = QHBoxLayout()
        rec_input_row.setSpacing(8)

        rec_input_row.addWidget(QLabel("Tên Macro:", rec_box))
        self.txt_macro_name = QLineEdit(rec_box)
        self.txt_macro_name.setPlaceholderText("VD: PIN_Shopee, Dang_Nhap_MB...")
        self.txt_macro_name.setText("PIN_Shopee")
        rec_input_row.addWidget(self.txt_macro_name, 2)

        rec_input_row.addWidget(QLabel("Độ trễ mỗi bước:", rec_box))
        self.spin_delay = QSpinBox(rec_box)
        self.spin_delay.setRange(50, 2000)
        self.spin_delay.setSingleStep(25)
        self.spin_delay.setValue(150)
        self.spin_delay.setSuffix(" ms")
        rec_input_row.addWidget(self.spin_delay)

        self.btn_record = QPushButton("⏺ Bắt đầu ghi", rec_box)
        self.btn_record.setObjectName("BtnRecordStart")
        self.btn_record.clicked.connect(self.toggle_recording)
        rec_input_row.addWidget(self.btn_record)

        rec_layout.addLayout(rec_input_row)

        self.lbl_record_status = QLabel("Trạng thái: Sẵn sàng ghi thao tác.", rec_box)
        self.lbl_record_status.setStyleSheet("color: #94A3B8; font-size: 10px;")
        rec_layout.addWidget(self.lbl_record_status)

        layout.addWidget(rec_box)

        # 2. KHỐI DANH SÁCH & PHÁT MACRO
        play_box = QFrame(self)
        play_box.setObjectName("SectionBox")
        play_layout = QVBoxLayout(play_box)
        play_layout.setContentsMargins(10, 8, 10, 8)
        play_layout.setSpacing(8)

        lbl_play_title = QLabel("▶ 2. Danh sách & Phát lại Macro (Nhấn phím F8 để phát nhanh)", play_box)
        lbl_play_title.setStyleSheet("font-weight: bold; color: #10B981;")
        play_layout.addWidget(lbl_play_title)

        play_row = QHBoxLayout()
        play_row.setSpacing(8)

        play_row.addWidget(QLabel("Chọn Macro:", play_box))
        self.cbo_macros = QComboBox(play_box)
        self.cbo_macros.currentIndexChanged.connect(self.on_macro_selection_changed)
        play_row.addWidget(self.cbo_macros, 2)

        self.btn_play = QPushButton("▶ Phát (F8)", play_box)
        self.btn_play.setObjectName("BtnPlay")
        self.btn_play.clicked.connect(self.play_selected_macro)
        play_row.addWidget(self.btn_play)

        self.btn_stop_play = QPushButton("⏹ Dừng", play_box)
        self.btn_stop_play.setObjectName("BtnStopPlay")
        self.btn_stop_play.clicked.connect(self.stop_playback)
        self.btn_stop_play.setEnabled(False)
        play_row.addWidget(self.btn_stop_play)

        self.btn_delete = QPushButton("🗑 Xóa", play_box)
        self.btn_delete.clicked.connect(self.delete_selected_macro)
        play_row.addWidget(self.btn_delete)

        self.btn_export_python = QPushButton("📋 Xuất code Python u2", play_box)
        self.btn_export_python.setObjectName("BtnPythonExport")
        self.btn_export_python.clicked.connect(self.export_to_python_script)
        play_row.addWidget(self.btn_export_python)

        play_layout.addLayout(play_row)
        layout.addWidget(play_box)

        # 3. DANH SÁCH CÁC BƯỚC CHI TIẾT
        lbl_steps = QLabel("📋 Danh sách các bước trong Macro đang chọn:", self)
        lbl_steps.setStyleSheet("font-weight: bold; color: #93C5FD;")
        layout.addWidget(lbl_steps)

        self.list_steps = QListWidget(self)
        layout.addWidget(self.list_steps, 1)

        # Footer hint
        footer = QLabel("💡 Mẹo: Khi đang soi XML, chỉ cần bấm phím F8 là hệ thống tự động phát lại Macro đang chọn!", self)
        footer.setStyleSheet("color: #64748B; font-size: 10px;")
        layout.addWidget(footer)

        self.refresh_macro_list()

    def refresh_macro_list(self):
        """Tải lại danh sách macro vào combobox."""
        macros = load_all_macros()
        self.cbo_macros.blockSignals(True)
        self.cbo_macros.clear()
        names = sorted(list(macros.keys()))
        for name in names:
            m = macros[name]
            steps_cnt = len(m.get("steps", []))
            self.cbo_macros.addItem(f"{name} ({steps_cnt} bước)", name)
        self.cbo_macros.blockSignals(False)

        if names:
            self.on_macro_selection_changed()
            if self.overlay:
                self.overlay.active_macro_name = names[0]
        else:
            self.list_steps.clear()
            self.list_steps.addItem("Chưa có Macro nào được lưu. Hãy bấm 'Bắt đầu ghi' ở trên!")

    def on_macro_selection_changed(self):
        """Cập nhật danh sách bước hiển thị khi người dùng đổi macro."""
        name = self.cbo_macros.currentData()
        if not name:
            self.list_steps.clear()
            return

        if self.overlay:
            self.overlay.active_macro_name = name

        macros = load_all_macros()
        m = macros.get(name, {})
        steps = m.get("steps", [])

        self.list_steps.clear()
        for idx, s in enumerate(steps, 1):
            lbl = s.get("label", "Click")
            x = s.get("x", 0)
            y = s.get("y", 0)
            d = s.get("delay_ms", 150)
            item_text = f"Bước {idx:02d}: Click ({x:4d}, {y:4d}) -> {lbl} [delay: {d}ms]"
            self.list_steps.addItem(item_text)

    def toggle_recording(self):
        """Bật/Tắt chế độ ghi Macro."""
        if not self.overlay:
            return

        if not self.overlay.is_recording_macro:
            # Bắt đầu ghi
            name = self.txt_macro_name.text().strip() or "Macro_Default"
            delay = self.spin_delay.value()
            self.overlay.macro_default_delay_ms = delay
            self.overlay.start_recording_macro(name)

            self.btn_record.setText("⏹ Dừng & Lưu")
            self.btn_record.setObjectName("BtnRecordStop")
            self.btn_record.setStyle(self.btn_record.style())
            self.lbl_record_status.setText(f"🔴 ĐANG GHI: '{name}' | Hãy thao tác bấm trên màn hình điện thoại...")
            self.lbl_record_status.setStyleSheet("color: #EF4444; font-weight: bold; font-size: 11px;")
            self.list_steps.clear()
            self.list_steps.addItem(f"=== Đang ghi chuỗi cho '{name}' ===")
        else:
            # Dừng ghi và lưu
            saved_name, count = self.overlay.stop_recording_macro()
            self.btn_record.setText("⏺ Bắt đầu ghi")
            self.btn_record.setObjectName("BtnRecordStart")
            self.btn_record.setStyle(self.btn_record.style())
            self.lbl_record_status.setText(f"✅ Đã lưu thành công '{saved_name}' với {count} bước!")
            self.lbl_record_status.setStyleSheet("color: #10B981; font-weight: bold; font-size: 11px;")
            self.refresh_macro_list()

    def on_step_recorded(self, step_data):
        """Được gọi theo thời gian thực khi overlay ghi nhận 1 click."""
        idx = self.list_steps.count()
        x = step_data.get("x", 0)
        y = step_data.get("y", 0)
        lbl = step_data.get("label", "Click")
        d = step_data.get("delay_ms", 150)
        self.list_steps.addItem(f"Bước {idx:02d}: Click ({x:4d}, {y:4d}) -> {lbl} [delay: {d}ms]")
        self.list_steps.scrollToBottom()

    def play_selected_macro(self):
        """Phát macro đang chọn."""
        name = self.cbo_macros.currentData()
        if not name:
            QMessageBox.warning(self, "Thông báo", "Vui lòng chọn hoặc ghi một Macro trước!")
            return

        if self.overlay:
            self.btn_play.setEnabled(False)
            self.btn_stop_play.setEnabled(True)
            self.overlay.play_macro(name, on_finished_cb=self._on_playback_finished)

    def stop_playback(self):
        """Dừng tiến trình phát macro."""
        if self.overlay and self.overlay.macro_playback_worker:
            self.overlay.macro_playback_worker.cancel()
        self.btn_play.setEnabled(True)
        self.btn_stop_play.setEnabled(False)

    def _on_playback_finished(self, success, msg):
        self.btn_play.setEnabled(True)
        self.btn_stop_play.setEnabled(False)
        self.lbl_record_status.setText(msg)
        self.lbl_record_status.setStyleSheet("color: #10B981;" if success else "color: #EF4444;")

    def delete_selected_macro(self):
        """Xóa macro đang chọn."""
        name = self.cbo_macros.currentData()
        if not name:
            return

        macros = load_all_macros()
        if name in macros:
            del macros[name]
            save_all_macros(macros)
            self.refresh_macro_list()

    def export_to_python_script(self):
        """Xuất chuỗi macro thành mã kịch bản Python uiautomator2 hoàn chỉnh vào clipboard."""
        name = self.cbo_macros.currentData()
        if not name:
            return

        macros = load_all_macros()
        m = macros.get(name, {})
        steps = m.get("steps", [])

        target_serial = self.overlay.device_serial if self.overlay else "SERIAL_CỦA_MÁY"

        lines = [
            f"# ==========================================================================",
            f"# KỊCH BẢN TỰ ĐỘNG HÓA UIAUTOMATOR2 - MACRO: {name}",
            f"# Sinh tự động bởi ScrcpySecureOverlay ({time.strftime('%Y-%m-%d %H:%M:%S')})",
            f"# ==========================================================================",
            f"import time",
            f"import uiautomator2 as u2",
            f"",
            f'SERIAL = "{target_serial or ""}"',
            f"d = u2.connect(SERIAL) if SERIAL else u2.connect()",
            f"",
            f'print("[START] Đang thực thi kịch bản \'{name}\'...")',
            f""
        ]

        for i, s in enumerate(steps, 1):
            x = s.get("x", 0)
            y = s.get("y", 0)
            d_sec = s.get("delay_ms", 150) / 1000.0
            lbl = s.get("label", "Click")
            lines.append(f"# Bước {i}: {lbl}")
            lines.append(f"d.click({x}, {y})")
            lines.append(f"time.sleep({d_sec:.2f})")
            lines.append("")

        lines.append('print("[DONE] Hoàn tất toàn bộ chuỗi kịch bản!")')
        py_code = "\n".join(lines)

        QApplication.clipboard().setText(py_code)
        QMessageBox.information(
            self,
            "Đã xuất mã Python",
            f"Đã sao chép thành công toàn bộ mã kịch bản Python cho Macro '{name}' ({len(steps)} bước) vào Clipboard!\n\nBạn có thể dán (Ctrl+V) ngay vào file .py để chạy."
        )


# ===========================================================================
# BỘ CÀI ĐẶT & GHI CHUỖI MÀN HÌNH XML (XML SEQUENCE / FLOW RECORDER)
# ===========================================================================

def get_recorder_settings_path():
    """Lấy đường dẫn tệp cấu hình recorder_settings.json."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(script_dir, "recorder_settings.json")

def get_default_recorder_settings():
    """Trả về cấu hình mặc định cho XML Recorder."""
    return {
        "output_dir": r"%USERPROFILE%\Downloads\XML_Flows",
        "create_subfolder": True,
        "polling_interval_ms": 1000,
        "debounce_delay_ms": 400,
        "detection_technique": "both",   # "both", "activity_only", "fingerprint_only"
        "similarity_threshold": 85,
        "trigger_on_user_click": True,
        "generate_flow_map": True,
        "max_screens": 50,
        "auto_open_folder_on_stop": True
    }

def load_recorder_settings():
    """Tải cấu hình từ recorder_settings.json hoặc trả về mặc định."""
    path = get_recorder_settings_path()
    defaults = get_default_recorder_settings()
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    defaults.update(data)
        except Exception as e:
            print(f"[SETTINGS] Không thể đọc recorder_settings.json: {e}")
    return defaults

def save_recorder_settings(settings_dict):
    """Lưu cấu hình vào recorder_settings.json."""
    path = get_recorder_settings_path()
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(settings_dict, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"[SETTINGS LỖI] Không thể lưu recorder_settings.json: {e}")
        return False

def extract_current_window_focus(device_serial):
    """Lấy tên Activity/Window Focus hiện tại qua dumpsys window (~20-40ms)."""
    adb_bin = REAL_ADB_PATH or "adb"
    cmd = [adb_bin]
    if device_serial:
        cmd += ["-s", str(device_serial)]
    cmd += ["shell", "dumpsys", "window"]
    try:
        creationflags = subprocess.CREATE_NO_WINDOW if sys.platform.startswith("win") else 0
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=3, creationflags=creationflags)
        for line in res.stdout.splitlines():
            if "mCurrentFocus" in line and "Window{" in line:
                m = re.search(r"Window\{[^}]*\s+([^}\s]+)\}", line)
                if m:
                    return m.group(1).strip()
    except Exception:
        pass
    return ""

def compute_xml_fingerprint(xml_text):
    """Tính toán mã băm vân tay cấu trúc của cây XML để nhận diện thay đổi."""
    if not xml_text:
        return "", set()
    try:
        root = ET.fromstring(xml_text.encode("utf-8"))
        items = []
        for n in root.iter():
            cls_name = n.attrib.get("class", "")
            res_id = n.attrib.get("resource-id", "")
            text = n.attrib.get("text", "").strip()
            desc = n.attrib.get("content-desc", "").strip()
            items.append((cls_name, res_id, text, desc))
        hash_val = hashlib.md5(repr(items).encode("utf-8")).hexdigest()
        return hash_val, set(items)
    except Exception:
        return "", set()


class XmlFlowWatcherThread(QThread):
    """Luồng nền tự động phát hiện thay đổi màn hình và ghi lại chuỗi tệp XML."""
    new_screen_detected = Signal(int, str, str)   # (step_idx, xml_path, activity_name)
    recording_status = Signal(str)                # status message
    recording_finished = Signal(int, str)         # (total_screens, session_folder)

    def __init__(self, device, target_serial, settings, demo_mode=False):
        super().__init__()
        self.device = device
        self.target_serial = target_serial
        self.settings = settings
        self.demo_mode = demo_mode
        self._is_running = True
        self.user_action_flag = False
        self.session_folder = ""
        self.steps = []
        self.last_activity = ""
        self.last_fingerprint = ""
        self.last_items_set = set()

    def notify_user_action(self):
        """Báo hiệu người dùng vừa thực hiện click hoặc gõ phím."""
        self.user_action_flag = True

    def stop_recording(self):
        """Dừng luồng ghi flow."""
        self._is_running = False

    def run(self):
        # 1. Khởi tạo thư mục phiên lưu trữ
        raw_out = self.settings.get("output_dir", r"%USERPROFILE%\Downloads\XML_Flows")
        base_dir = os.path.expandvars(raw_out)
        timestamp = time.strftime("%Y%m%d_%H%M%S")

        if self.settings.get("create_subfolder", True):
            self.session_folder = os.path.join(base_dir, f"Flow_{timestamp}")
        else:
            self.session_folder = base_dir

        try:
            os.makedirs(self.session_folder, exist_ok=True)
        except Exception as e:
            self.recording_status.emit(f"❌ Không thể tạo thư mục lưu trữ: {e}")
            self.recording_finished.emit(0, "")
            return

        interval = max(0.3, self.settings.get("polling_interval_ms", 1000) / 1000.0)
        debounce = max(0.1, self.settings.get("debounce_delay_ms", 400) / 1000.0)
        technique = self.settings.get("detection_technique", "both")
        sim_threshold = float(self.settings.get("similarity_threshold", 85)) / 100.0
        max_screens = int(self.settings.get("max_screens", 50))

        step_idx = 0

        # 2. Chụp Snapshot màn hình đầu tiên (Step 1)
        initial_xml = self._dump_current_xml()
        if initial_xml:
            act = self._get_current_activity()
            fp, items_set = compute_xml_fingerprint(initial_xml)
            step_idx = 1
            self.last_activity = act
            self.last_fingerprint = fp
            self.last_items_set = items_set

            xml_filename = f"step_{step_idx:03d}_{self._clean_name(act)}.xml"
            xml_path = os.path.join(self.session_folder, xml_filename)
            with open(xml_path, "w", encoding="utf-8") as f:
                f.write(initial_xml)

            self.steps.append({
                "step_index": step_idx,
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "activity": act,
                "xml_file": xml_filename,
                "trigger": "initial"
            })
            self._save_flow_map()
            self.new_screen_detected.emit(step_idx, xml_path, act)

        # 3. Vòng lặp phát hiện thay đổi
        while self._is_running:
            # Nếu người dùng vừa click -> Đợi debounce để app render xong
            if self.user_action_flag and self.settings.get("trigger_on_user_click", True):
                self.user_action_flag = False
                time.sleep(debounce)
            else:
                # Ngủ thăm dò định kỳ chia nhỏ để đáp ứng dừng ngay
                slept = 0.0
                while slept < interval and self._is_running:
                    if self.user_action_flag and self.settings.get("trigger_on_user_click", True):
                        break
                    time.sleep(0.1)
                    slept += 0.1

            if not self._is_running:
                break

            changed = False
            cur_act = ""
            new_xml = ""

            # Kiểm tra Kỹ thuật 1: dumpsys window focus
            if technique in ("activity_only", "both"):
                cur_act = self._get_current_activity()
                if cur_act and cur_act != self.last_activity:
                    changed = True

            # Kiểm tra Kỹ thuật 2: XML Fingerprint
            if not changed and technique in ("fingerprint_only", "both"):
                new_xml = self._dump_current_xml()
                if new_xml:
                    fp, items_set = compute_xml_fingerprint(new_xml)
                    if fp != self.last_fingerprint:
                        # Kiểm tra ngưỡng tương đồng Jaccard
                        if self.last_items_set and items_set:
                            union_len = len(self.last_items_set.union(items_set))
                            if union_len > 0:
                                sim = len(self.last_items_set.intersection(items_set)) / float(union_len)
                                if sim < sim_threshold:
                                    changed = True
                            else:
                                changed = True
                        else:
                            changed = True

            # Nếu phát hiện màn hình thay đổi -> Lưu snapshot mới
            if changed:
                time.sleep(debounce)
                if not new_xml:
                    new_xml = self._dump_current_xml()

                if new_xml:
                    step_idx += 1
                    if not cur_act:
                        cur_act = self._get_current_activity()

                    fp, items_set = compute_xml_fingerprint(new_xml)
                    self.last_activity = cur_act
                    self.last_fingerprint = fp
                    self.last_items_set = items_set

                    xml_filename = f"step_{step_idx:03d}_{self._clean_name(cur_act)}.xml"
                    xml_path = os.path.join(self.session_folder, xml_filename)
                    with open(xml_path, "w", encoding="utf-8") as f:
                        f.write(new_xml)

                    self.steps.append({
                        "step_index": step_idx,
                        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "activity": cur_act,
                        "xml_file": xml_filename,
                        "trigger": "auto_detected"
                    })
                    self._save_flow_map()
                    self.new_screen_detected.emit(step_idx, xml_path, cur_act)

                    if step_idx >= max_screens:
                        self.recording_status.emit(f"Đã đạt giới hạn tối đa {max_screens} màn hình!")
                        break

        self._save_flow_map()
        self.recording_finished.emit(step_idx, self.session_folder)

    def _get_current_activity(self):
        if self.demo_mode:
            acts = ["ShopeePayLogin", "ShopeePayPinPad", "OtpVerifyDialog", "PaymentSuccessScreen"]
            idx = min(len(acts) - 1, len(self.steps))
            return acts[idx]
        return extract_current_window_focus(self.target_serial) or "MainWindow"

    def _dump_current_xml(self):
        if self.demo_mode:
            return f"""<hierarchy rotation="0">
              <node class="android.widget.FrameLayout" bounds="[0,0][1080,2400]">
                <node class="android.widget.TextView" text="Màn hình Demo Bước {len(self.steps)+1}" bounds="[60,300][980,420]" />
              </node>
            </hierarchy>"""
        try:
            if self.device:
                return self.device.dump_hierarchy(compressed=False)
        except Exception:
            pass

        # Fallback qua adb uiautomator dump
        adb_bin = REAL_ADB_PATH or "adb"
        serial_args = ["-s", str(self.target_serial)] if self.target_serial else []
        try:
            subprocess.run([adb_bin] + serial_args + ["shell", "uiautomator", "dump", "/sdcard/window_dump_temp.xml"], capture_output=True, timeout=5)
            tmp_local = os.path.join(os.environ.get("TEMP", "."), "window_dump_temp.xml")
            subprocess.run([adb_bin] + serial_args + ["pull", "/sdcard/window_dump_temp.xml", tmp_local], capture_output=True, timeout=5)
            if os.path.isfile(tmp_local):
                with open(tmp_local, "r", encoding="utf-8", errors="replace") as f:
                    return f.read()
        except Exception:
            pass
        return ""

    def _clean_name(self, name_str):
        clean = re.sub(r"[^a-zA-Z0-9_]+", "_", name_str.split("/")[-1])
        return clean[:30] if clean else "Screen"

    def _save_flow_map(self):
        if not self.settings.get("generate_flow_map", True) or not self.session_folder:
            return
        manifest = {
            "flow_name": os.path.basename(self.session_folder),
            "device_serial": str(self.target_serial or "demo"),
            "total_screens": len(self.steps),
            "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "steps": self.steps
        }
        try:
            manifest_path = os.path.join(self.session_folder, "flow_map.json")
            with open(manifest_path, "w", encoding="utf-8") as f:
                json.dump(manifest, f, ensure_ascii=False, indent=2)
        except Exception:
            pass


class XmlRecorderSettingsDialog(QDialog):
    """
    Cửa sổ Cài đặt chi tiết cho tính năng XML Sequence Recorder:
    - Cài đặt chu kỳ kiểm tra (polling) và độ trễ ổn định (debounce).
    - Tùy chỉnh đường dẫn lưu thư mục xuất XML.
    - Lựa chọn kỹ thuật phát hiện: dumpsys, vân tay XML, hoặc cả 2.
    - Bộ lọc chống nhiễu và các tùy chọn tự động hóa phiên ghi.
    """
    def __init__(self, overlay=None, parent=None):
        super().__init__(parent)
        self.overlay = overlay
        self.settings = load_recorder_settings()

        self.setWindowTitle("⚙️ Cài Đặt Bộ Ghi Chuỗi Màn Hình (XML Flow Recorder)")
        self.resize(620, 560)
        self.setMinimumSize(540, 480)
        self.setWindowFlags(
            Qt.Window |
            Qt.WindowStaysOnTopHint |
            Qt.WindowCloseButtonHint
        )

        self.setStyleSheet("""
            QDialog {
                background-color: #0A0E17;
                color: #F8FAFC;
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            }
            QGroupBox {
                background-color: #0F172A;
                border: 1px solid #334155;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 14px;
                font-weight: bold;
                font-size: 11px;
                color: #38BDF8;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
            }
            QLabel {
                color: #CBD5E1;
                font-size: 11px;
            }
            QLineEdit, QSpinBox {
                background-color: #1E293B;
                color: #F8FAFC;
                border: 1px solid #475569;
                border-radius: 5px;
                padding: 5px 8px;
                font-size: 11px;
            }
            QLineEdit:focus, QSpinBox:focus {
                border-color: #00F0FF;
            }
            QRadioButton, QCheckBox {
                color: #E2E8F0;
                font-size: 11px;
                spacing: 6px;
            }
            QRadioButton::indicator, QCheckBox::indicator {
                width: 13px;
                height: 13px;
                border: 1px solid #64748B;
                border-radius: 3px;
                background-color: #1E293B;
            }
            QRadioButton::indicator:checked, QCheckBox::indicator:checked {
                background-color: #0284C7;
                border-color: #38BDF8;
            }
            QPushButton {
                background-color: #1E293B;
                color: #F8FAFC;
                border: 1px solid #475569;
                border-radius: 5px;
                padding: 6px 14px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #334155;
                border-color: #94A3B8;
            }
            #BtnSaveSettings {
                background-color: #065F46;
                color: #ECFDF5;
                border: 1px solid #10B981;
            }
            #BtnSaveSettings:hover {
                background-color: #059669;
            }
            #BtnStartFlowNow {
                background-color: #991B1B;
                color: #FEE2E2;
                border: 1px solid #EF4444;
            }
            #BtnStartFlowNow:hover {
                background-color: #DC2626;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        # Tiêu đề
        title_lbl = QLabel("⚙️ CẤU HÌNH BỘ TỰ ĐỘNG GHI CHUỖI MÀN HÌNH XML (FLOW RECORDER)", self)
        title_lbl.setStyleSheet("font-size: 12px; font-weight: bold; color: #38BDF8;")
        layout.addWidget(title_lbl)

        # 1. GROUP: THƯ MỤC LƯU TRỮ
        grp_dir = QGroupBox("1. Thư mục xuất file XML", self)
        l_dir = QVBoxLayout(grp_dir)
        l_dir.setSpacing(6)

        row_dir = QHBoxLayout()
        self.txt_out_dir = QLineEdit(grp_dir)
        self.txt_out_dir.setText(self.settings.get("output_dir", r"%USERPROFILE%\Downloads\XML_Flows"))
        row_dir.addWidget(self.txt_out_dir, 3)

        btn_browse = QPushButton("📂 Chọn thư mục", grp_dir)
        btn_browse.clicked.connect(self._browse_directory)
        row_dir.addWidget(btn_browse)

        btn_default_dir = QPushButton("Mặc định", grp_dir)
        btn_default_dir.clicked.connect(self._reset_default_directory)
        row_dir.addWidget(btn_default_dir)

        l_dir.addLayout(row_dir)

        self.chk_subfolder = QCheckBox("Tự động tạo thư mục con theo Session ngày_giờ (Flow_YYYYMMDD_HHMMSS)", grp_dir)
        self.chk_subfolder.setChecked(self.settings.get("create_subfolder", True))
        l_dir.addWidget(self.chk_subfolder)

        layout.addWidget(grp_dir)

        # 2. GROUP: THỜI GIAN GỌI & ĐỘ TRỄ
        grp_time = QGroupBox("2. Chu kỳ kiểm tra & Độ trễ ổn định (Timing & Delays)", self)
        l_time = QVBoxLayout(grp_time)
        l_time.setSpacing(6)

        row_poll = QHBoxLayout()
        row_poll.addWidget(QLabel("Chu kỳ kiểm tra định kỳ (Polling Interval):", grp_time))
        self.spin_poll = QSpinBox(grp_time)
        self.spin_poll.setRange(300, 5000)
        self.spin_poll.setSingleStep(100)
        self.spin_poll.setValue(self.settings.get("polling_interval_ms", 1000))
        self.spin_poll.setSuffix(" ms")
        row_poll.addWidget(self.spin_poll)
        row_poll.addWidget(QLabel("(Mặc định: 1000ms)", grp_time))
        row_poll.addStretch()
        l_time.addLayout(row_poll)

        row_deb = QHBoxLayout()
        row_deb.addWidget(QLabel("Thời gian chờ giao diện ổn định sau khi click (Debounce):", grp_time))
        self.spin_deb = QSpinBox(grp_time)
        self.spin_deb.setRange(100, 2000)
        self.spin_deb.setSingleStep(50)
        self.spin_deb.setValue(self.settings.get("debounce_delay_ms", 400))
        self.spin_deb.setSuffix(" ms")
        row_deb.addWidget(self.spin_deb)
        row_deb.addWidget(QLabel("(Mặc định: 400ms)", grp_time))
        row_deb.addStretch()
        l_time.addLayout(row_deb)

        layout.addWidget(grp_time)

        # 3. GROUP: KỸ THUẬT KIỂM TRA THAY ĐỔI
        grp_tech = QGroupBox("3. Kỹ thuật nhận diện màn hình thay đổi (Change Detection)", self)
        l_tech = QVBoxLayout(grp_tech)
        l_tech.setSpacing(6)

        self.btn_grp_tech = QButtonGroup(self)
        self.rad_both = QRadioButton("Cả 2 kỹ thuật (Khuyên dùng: Kết hợp dumpsys Window Focus + Vân tay XML)", grp_tech)
        self.rad_act = QRadioButton("Kỹ thuật 1: Chỉ kiểm tra Window/Activity Focus (dumpsys siêu nhẹ ~20ms)", grp_tech)
        self.rad_fp = QRadioButton("Kỹ thuật 2: Chỉ so sánh cấu trúc vân tay XML (Fingerprint MD5 Hash)", grp_tech)

        self.btn_grp_tech.addButton(self.rad_both, 1)
        self.btn_grp_tech.addButton(self.rad_act, 2)
        self.btn_grp_tech.addButton(self.rad_fp, 3)

        cur_t = self.settings.get("detection_technique", "both")
        if cur_t == "activity_only":
            self.rad_act.setChecked(True)
        elif cur_t == "fingerprint_only":
            self.rad_fp.setChecked(True)
        else:
            self.rad_both.setChecked(True)

        l_tech.addWidget(self.rad_both)
        l_tech.addWidget(self.rad_act)
        l_tech.addWidget(self.rad_fp)

        row_sim = QHBoxLayout()
        row_sim.addWidget(QLabel("Ngưỡng tương đồng chống nhiễu (Similarity Threshold):", grp_tech))
        self.spin_sim = QSpinBox(grp_tech)
        self.spin_sim.setRange(50, 99)
        self.spin_sim.setValue(self.settings.get("similarity_threshold", 85))
        self.spin_sim.setSuffix(" %")
        row_sim.addWidget(self.spin_sim)
        row_sim.addWidget(QLabel("(Bỏ qua thay đổi nhỏ nếu cấu trúc trùng > 85%)", grp_tech))
        row_sim.addStretch()
        l_tech.addLayout(row_sim)

        layout.addWidget(grp_tech)

        # 4. GROUP: TÙY CHỌN BỔ SUNG
        grp_extra = QGroupBox("4. Tùy chọn nâng cao & Tự động hóa", self)
        l_extra = QVBoxLayout(grp_extra)
        l_extra.setSpacing(6)

        self.chk_trigger_click = QCheckBox("Tự động kích hoạt kiểm tra ngay sau mỗi lần click chuột / gõ phím của người dùng", grp_extra)
        self.chk_trigger_click.setChecked(self.settings.get("trigger_on_user_click", True))
        l_extra.addWidget(self.chk_trigger_click)

        self.chk_flow_map = QCheckBox("Tự động tạo tệp sơ đồ chuyển trạng thái flow_map.json trong thư mục", grp_extra)
        self.chk_flow_map.setChecked(self.settings.get("generate_flow_map", True))
        l_extra.addWidget(self.chk_flow_map)

        self.chk_auto_open = QCheckBox("Tự động mở thư mục lưu trữ sau khi bấm dừng phiên ghi", grp_extra)
        self.chk_auto_open.setChecked(self.settings.get("auto_open_folder_on_stop", True))
        l_extra.addWidget(self.chk_auto_open)

        row_max = QHBoxLayout()
        row_max.addWidget(QLabel("Số màn hình tối đa trong một phiên:", grp_extra))
        self.spin_max = QSpinBox(grp_extra)
        self.spin_max.setRange(5, 200)
        self.spin_max.setValue(self.settings.get("max_screens", 50))
        self.spin_max.setSuffix(" màn hình")
        row_max.addWidget(self.spin_max)
        row_max.addStretch()
        l_extra.addLayout(row_max)

        layout.addWidget(grp_extra)

        # Hàng nút bấm điều khiển
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        btn_save = QPushButton("💾 Lưu cài đặt", self)
        btn_save.setObjectName("BtnSaveSettings")
        btn_save.clicked.connect(self._save_and_close)
        btn_row.addWidget(btn_save)

        btn_reset = QPushButton("🔄 Khôi phục mặc định", self)
        btn_reset.clicked.connect(self._reset_all_defaults)
        btn_row.addWidget(btn_reset)

        btn_start_flow = QPushButton("🔴 Bắt đầu ghi Flow ngay", self)
        btn_start_flow.setObjectName("BtnStartFlowNow")
        btn_start_flow.clicked.connect(self._start_flow_immediately)
        btn_row.addWidget(btn_start_flow)

        btn_close = QPushButton("Đóng", self)
        btn_close.clicked.connect(self.close)
        btn_row.addWidget(btn_close)

        layout.addLayout(btn_row)

    def _browse_directory(self):
        cur = os.path.expandvars(self.txt_out_dir.text().strip())
        d = QFileDialog.getExistingDirectory(self, "Chọn thư mục lưu XML Flow", cur)
        if d:
            self.txt_out_dir.setText(d)

    def _reset_default_directory(self):
        self.txt_out_dir.setText(r"%USERPROFILE%\Downloads\XML_Flows")

    def _reset_all_defaults(self):
        defs = get_default_recorder_settings()
        self.txt_out_dir.setText(defs["output_dir"])
        self.chk_subfolder.setChecked(defs["create_subfolder"])
        self.spin_poll.setValue(defs["polling_interval_ms"])
        self.spin_deb.setValue(defs["debounce_delay_ms"])
        self.rad_both.setChecked(True)
        self.spin_sim.setValue(defs["similarity_threshold"])
        self.chk_trigger_click.setChecked(defs["trigger_on_user_click"])
        self.chk_flow_map.setChecked(defs["generate_flow_map"])
        self.chk_auto_open.setChecked(defs["auto_open_folder_on_stop"])
        self.spin_max.setValue(defs["max_screens"])

    def get_current_ui_settings(self):
        if self.rad_act.isChecked():
            tech = "activity_only"
        elif self.rad_fp.isChecked():
            tech = "fingerprint_only"
        else:
            tech = "both"

        return {
            "output_dir": self.txt_out_dir.text().strip(),
            "create_subfolder": self.chk_subfolder.isChecked(),
            "polling_interval_ms": self.spin_poll.value(),
            "debounce_delay_ms": self.spin_deb.value(),
            "detection_technique": tech,
            "similarity_threshold": self.spin_sim.value(),
            "trigger_on_user_click": self.chk_trigger_click.isChecked(),
            "generate_flow_map": self.chk_flow_map.isChecked(),
            "max_screens": self.spin_max.value(),
            "auto_open_folder_on_stop": self.chk_auto_open.isChecked()
        }

    def _save_and_close(self):
        try:
            new_settings = self.get_current_ui_settings()
            save_recorder_settings(new_settings)
            if self.overlay:
                self.overlay.recorder_settings = new_settings
                self.overlay.lbl_status.setText("✅ Đã lưu cấu hình XML Recorder!")
            QMessageBox.information(self, "Thành công", "Đã lưu thành công các cài đặt XML Flow Recorder!")
            self.close()
        except Exception as e:
            print(f"[CÀI ĐẶT LỖI] {str(e)}")
            QMessageBox.critical(self, "Lỗi", f"Không thể lưu cài đặt: {str(e)}")

    def _start_flow_immediately(self):
        self._save_and_close()
        if self.overlay:
            self.overlay.start_flow_recording()

# ===========================================================================
# LỚP GIAO DIỆN CHÍNH: OVERLAY TRONG SUỐT (TRANSPARENT OVERLAY)
# ===========================================================================


# ===========================================================================
# THANH ĐIỀU KHIỂN NGOẠI VI (EXTERNAL CONTROL DOCK - NẰM NGOÀI MÀN HÌNH ĐIỆN THOẠI)
# ===========================================================================

class ExternalControlDock(QWidget):
    """
    Thanh điều khiển ngoại vi độc lập:
    - Nằm hoàn toàn bên ngoài cửa sổ QtScrcpy (ngay dưới đáy, không che khuất màn hình).
    - Tự động di chuyển bám dính theo cửa sổ QtScrcpy và tự động căn giữa.
    - Bố cục 2 tầng khoa học:
        + Tầng 1: Các nút hành động chính (Soi XML, Lệnh ADB, Macro, Flow XML, Cài đặt, Xuất XML, Chia lưới, Tắt XML).
        + Tầng 2: Bộ lọc phần tử (khi soi) / Thông tin thiết bị & Trạng thái (khi thường) + Nút Thoát.
    - Xử lý va chạm viền Taskbar thông minh.
    """
    def __init__(self, overlay, parent=None):
        super().__init__(parent)
        self.overlay = overlay
        self.setObjectName("ExternalControlDock")
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self._build_ui()

    def _build_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.main_frame = QFrame(self)
        self.main_frame.setObjectName("MainDockFrame")
        self.main_frame.setStyleSheet("""
            #MainDockFrame {
                background-color: rgba(11, 17, 30, 245);
                border: 1px solid rgba(0, 240, 255, 110);
                border-radius: 9px;
            }
            QPushButton {
                color: #FFFFFF;
                font-weight: bold;
                font-size: 11px;
                padding: 5px 10px;
                border-radius: 5px;
                border: none;
            }
            #BtnScan {
                background-color: #0284C7;
            }
            #BtnScan:hover {
                background-color: #0369A1;
            }
            #BtnCancel {
                background-color: #DC2626;
            }
            #BtnCancel:hover {
                background-color: #B91C1C;
            }
            #BtnAdb {
                background-color: #064E3B;
                color: #4ADE80;
                border: 1px solid #10B981;
                font-family: 'Consolas', monospace;
                font-size: 11px;
                font-weight: bold;
            }
            #BtnAdb:hover {
                background-color: #047857;
                color: #86EFAC;
                border-color: #34D399;
            }
            #BtnMacro {
                background-color: #4C1D95;
                color: #DDD6FE;
                border: 1px solid #7C3AED;
                font-family: 'Consolas', monospace;
                font-size: 11px;
                font-weight: bold;
            }
            #BtnMacro:hover {
                background-color: #5B21B6;
                color: #FFFFFF;
                border-color: #A78BFA;
            }
            #BtnFlow {
                background-color: #991B1B;
                color: #FEE2E2;
                border: 1px solid #EF4444;
                font-family: 'Consolas', monospace;
                font-size: 11px;
                font-weight: bold;
            }
            #BtnFlow:hover {
                background-color: #DC2626;
                color: #FFFFFF;
            }
            #BtnFlowRecording {
                background-color: #EA580C;
                color: #FFFFFF;
                border: 1px solid #F97316;
                font-family: 'Consolas', monospace;
                font-size: 11px;
                font-weight: bold;
            }
            #BtnRecSettings {
                background-color: #1E293B;
                color: #38BDF8;
                border: 1px solid #0EA5E9;
                font-size: 12px;
                padding: 4px 8px;
            }
            #BtnRecSettings:hover {
                background-color: #0369A1;
                color: #FFFFFF;
            }
            #BtnExport {
                background-color: #059669;
            }
            #BtnExport:hover {
                background-color: #047857;
            }
            #BtnDraw {
                background-color: #78350F;
                color: #FEF3C7;
                border: 1px solid #D97706;
                font-family: 'Consolas', monospace;
                font-size: 11px;
                font-weight: bold;
            }
            #BtnDraw:hover {
                background-color: #92400E;
                color: #FFFFFF;
                border-color: #FBBF24;
            }
            #BtnDrawActive {
                background-color: #DC2626;
                color: #FFFFFF;
                border: 1px solid #EF4444;
                font-family: 'Consolas', monospace;
                font-size: 11px;
                font-weight: bold;
            }
            #BtnDrawActive:hover {
                background-color: #B91C1C;
                color: #FFFFFF;
            }
            #BtnGrid {
                background-color: #7C3AED;
            }
            #BtnGrid:hover {
                background-color: #6D28D9;
            }
            #BtnExit {
                background-color: rgba(127, 29, 29, 210);
                color: #FCA5A5;
                border: 1px solid #991B1B;
                font-size: 10px;
                padding: 3px 8px;
                border-radius: 4px;
            }
            #BtnExit:hover {
                background-color: #DC2626;
                color: #FFFFFF;
            }
            #DeviceLabel {
                color: #00F0FF;
                font-size: 10px;
                font-weight: bold;
                font-family: 'Consolas', monospace;
            }
            #StatusLabel {
                color: #38BDF8;
                font-size: 10px;
                font-weight: 500;
            }
            #FilterBar {
                background: transparent;
                border: none;
            }
            QCheckBox {
                color: #CBD5E1;
                font-size: 10px;
                font-weight: 500;
                spacing: 4px;
            }
            QCheckBox::indicator {
                width: 12px;
                height: 12px;
                border-radius: 3px;
                border: 1px solid #475569;
                background-color: #1E293B;
            }
            QCheckBox::indicator:checked {
                background-color: #0284C7;
                border-color: #38BDF8;
            }
            #BtnFilterAll {
                background-color: #1E293B;
                color: #94A3B8;
                border: 1px solid #334155;
                border-radius: 3px;
                padding: 2px 6px;
                font-size: 10px;
                font-weight: bold;
            }
            #BtnFilterAll:hover {
                background-color: #334155;
                color: #FFFFFF;
            }
            #LblFilterCount {
                color: #C084FC;
                font-size: 10px;
                font-weight: bold;
            }
            #DividerLine {
                background-color: rgba(51, 65, 85, 180);
                max-height: 1px;
            }
        """)

        frame_layout = QVBoxLayout(self.main_frame)
        frame_layout.setContentsMargins(8, 6, 8, 6)
        frame_layout.setSpacing(5)

        # -------------------------------------------------------------------
        # TẦNG 1: DẢI NÚT HÀNH ĐỘNG CHÍNH
        # -------------------------------------------------------------------
        row1 = QHBoxLayout()
        row1.setContentsMargins(0, 0, 0, 0)
        row1.setSpacing(5)

        # Nút Soi XML (F5)
        self.btn_scan = QPushButton("🔍 Soi XML", self.main_frame)
        self.btn_scan.setObjectName("BtnScan")
        self.btn_scan.setCursor(Qt.PointingHandCursor)
        self.btn_scan.setToolTip("Quét và hiển thị cây phân cấp giao diện XML (Phím F5)")
        self.btn_scan.clicked.connect(self.overlay.toggle_scan_mode)
        row1.addWidget(self.btn_scan)

        # Nút Tắt XML (ESC) - Chỉ hiện khi đang soi
        self.btn_cancel = QPushButton("❌ Tắt (ESC)", self.main_frame)
        self.btn_cancel.setObjectName("BtnCancel")
        self.btn_cancel.setCursor(Qt.PointingHandCursor)
        self.btn_cancel.setToolTip("Thoát chế độ soi XML (Phím ESC)")
        self.btn_cancel.clicked.connect(self.overlay.exit_scan_mode)
        self.btn_cancel.setVisible(False)
        row1.addWidget(self.btn_cancel)

        # Nút Lệnh ADB (F7)
        self.btn_adb = QPushButton("💻 Lệnh ADB", self.main_frame)
        self.btn_adb.setObjectName("BtnAdb")
        self.btn_adb.setCursor(Qt.PointingHandCursor)
        self.btn_adb.setToolTip("Mở cửa sổ dòng lệnh ADB nhanh (Khóa chặt thiết bị đích) - Phím F7")
        self.btn_adb.clicked.connect(self.overlay.open_adb_terminal)
        row1.addWidget(self.btn_adb)

        # Nút Macro (F8)
        self.btn_macro = QPushButton("🎬 Macro", self.main_frame)
        self.btn_macro.setObjectName("BtnMacro")
        self.btn_macro.setCursor(Qt.PointingHandCursor)
        self.btn_macro.setToolTip("Trình ghi & phát lại chuỗi thao tác Macro (Phím F8)")
        self.btn_macro.clicked.connect(self.overlay.open_macro_manager)
        row1.addWidget(self.btn_macro)

        # Cụm Flow XML + Cài đặt
        flow_group = QHBoxLayout()
        flow_group.setSpacing(2)

        self.btn_flow = QPushButton("🔴 Flow XML", self.main_frame)
        self.btn_flow.setObjectName("BtnFlow")
        self.btn_flow.setCursor(Qt.PointingHandCursor)
        self.btn_flow.setToolTip("Tự động phát hiện thay đổi và ghi lại chuỗi màn hình XML")
        self.btn_flow.clicked.connect(self.overlay.toggle_flow_recording)
        flow_group.addWidget(self.btn_flow)

        self.btn_rec_settings = QPushButton("⚙️", self.main_frame)
        self.btn_rec_settings.setObjectName("BtnRecSettings")
        self.btn_rec_settings.setCursor(Qt.PointingHandCursor)
        self.btn_rec_settings.setToolTip("Cài đặt thông số chi tiết XML Flow Recorder")
        self.btn_rec_settings.clicked.connect(self.overlay.open_recorder_settings)
        flow_group.addWidget(self.btn_rec_settings)

        row1.addLayout(flow_group)

        # Nút Xuất XML (Ctrl+S / F6)
        self.btn_export = QPushButton("📥 Xuất XML", self.main_frame)
        self.btn_export.setObjectName("BtnExport")
        self.btn_export.setCursor(Qt.PointingHandCursor)
        self.btn_export.setToolTip("Trích xuất file XML đầy đủ layout & text ra Downloads (Ctrl+S / F6)")
        self.btn_export.clicked.connect(self.overlay.export_xml_hierarchy)
        row1.addWidget(self.btn_export)

        # Nút Vẽ Khung Container (F9) - Chỉ hiện khi đang soi
        self.btn_draw = QPushButton("✏️ Vẽ Khung", self.main_frame)
        self.btn_draw.setObjectName("BtnDraw")
        self.btn_draw.setCursor(Qt.PointingHandCursor)
        self.btn_draw.setToolTip("Kéo thả chuột vẽ khung Container bàn phím ảo mới (#Container01) - Phím F9")
        self.btn_draw.clicked.connect(self.overlay.toggle_drawing_container)
        self.btn_draw.setVisible(False)
        row1.addWidget(self.btn_draw)

        # Nút Chia lưới (khi đang soi)
        self.btn_grid = QPushButton("📐 Chia lưới", self.main_frame)
        self.btn_grid.setObjectName("BtnGrid")
        self.btn_grid.setCursor(Qt.PointingHandCursor)
        self.btn_grid.setToolTip("Chia khung thành bảng bàn phím ảo (Hoặc click chuột phải vào khung)")
        self.btn_grid.clicked.connect(self.overlay.on_grid_button_clicked)
        self.btn_grid.setVisible(False)
        row1.addWidget(self.btn_grid)

        row1.addStretch()
        frame_layout.addLayout(row1)

        # Đường kẻ phân cách mỏng giữa 2 tầng
        divider = QFrame(self.main_frame)
        divider.setObjectName("DividerLine")
        divider.setFrameShape(QFrame.HLine)
        divider.setFixedHeight(1)
        frame_layout.addWidget(divider)

        # -------------------------------------------------------------------
        # TẦNG 2: BỘ LỌC PHẦN TỬ / THÔNG TIN THIẾT BỊ + TRẠNG THÁI + NÚT THOÁT
        # -------------------------------------------------------------------
        row2 = QHBoxLayout()
        row2.setContentsMargins(0, 0, 0, 0)
        row2.setSpacing(6)

        # Container cho bộ lọc (chỉ hiện khi đang soi)
        self.filter_container = QWidget(self.main_frame)
        self.filter_container.setObjectName("FilterBar")
        filt_lay = QHBoxLayout(self.filter_container)
        filt_lay.setContentsMargins(0, 0, 0, 0)
        filt_lay.setSpacing(6)

        lbl_filter = QLabel("🔍 Lọc:", self.filter_container)
        lbl_filter.setStyleSheet("color: #38BDF8; font-size: 10px; font-weight: bold;")
        filt_lay.addWidget(lbl_filter)

        self.chk_clickable = QCheckBox("Nút bấm", self.filter_container)
        self.chk_clickable.setChecked(True)
        self.chk_clickable.setToolTip("Chỉ hiển thị các phần tử có thể click (Clickable)")
        self.chk_clickable.toggled.connect(self.overlay.on_filter_changed)
        filt_lay.addWidget(self.chk_clickable)

        self.chk_input = QCheckBox("Ô nhập", self.filter_container)
        self.chk_input.setChecked(True)
        self.chk_input.setToolTip("Chỉ hiển thị các ô nhập liệu (EditText, PIN, Password)")
        self.chk_input.toggled.connect(self.overlay.on_filter_changed)
        filt_lay.addWidget(self.chk_input)

        self.chk_text = QCheckBox("Có chữ", self.filter_container)
        self.chk_text.setChecked(True)
        self.chk_text.setToolTip("Chỉ hiển thị các phần tử có chữ/mô tả (Text/Desc)")
        self.chk_text.toggled.connect(self.overlay.on_filter_changed)
        filt_lay.addWidget(self.chk_text)

        self.chk_keypad = QCheckBox("⌨ Bàn phím", self.filter_container)
        self.chk_keypad.setChecked(False)
        self.chk_keypad.setToolTip("Chỉ hiển thị vùng bàn phím ảo, PIN pad hoặc các khung tự vẽ")
        self.chk_keypad.toggled.connect(self.overlay.on_filter_changed)
        filt_lay.addWidget(self.chk_keypad)

        self.btn_filter_all = QPushButton("Tất cả", self.filter_container)
        self.btn_filter_all.setObjectName("BtnFilterAll")
        self.btn_filter_all.setToolTip("Bật hiển thị tất cả phần tử (kể cả ViewGroup/FrameLayout rỗng)")
        self.btn_filter_all.clicked.connect(self.overlay.on_filter_show_all_clicked)
        filt_lay.addWidget(self.btn_filter_all)

        self.lbl_filter_count = QLabel("(0/0)", self.filter_container)
        self.lbl_filter_count.setObjectName("LblFilterCount")
        filt_lay.addWidget(self.lbl_filter_count)

        self.filter_container.setVisible(False)
        row2.addWidget(self.filter_container)

        # Label thiết bị (hiện khi không soi)
        self.lbl_device = QLabel("● Đang kết nối...", self.main_frame)
        self.lbl_device.setObjectName("DeviceLabel")
        row2.addWidget(self.lbl_device)

        # Nhãn trạng thái
        self.lbl_status = QLabel(self.overlay.status_message, self.main_frame)
        self.lbl_status.setObjectName("StatusLabel")
        row2.addWidget(self.lbl_status)

        row2.addStretch()

        # Nút Thoát
        self.btn_exit = QPushButton("⏻ Thoát", self.main_frame)
        self.btn_exit.setObjectName("BtnExit")
        self.btn_exit.setCursor(Qt.PointingHandCursor)
        self.btn_exit.setToolTip("Đóng hoàn toàn ứng dụng Overlay")
        self.btn_exit.clicked.connect(self.overlay.close_application)
        row2.addWidget(self.btn_exit)

        frame_layout.addLayout(row2)
        main_layout.addWidget(self.main_frame)

    def sync_position(self, target_x, target_y, target_w, target_h):
        """Đồng bộ vị trí dock nằm ngay mép dưới bên ngoài cửa sổ QtScrcpy."""
        hint = self.sizeHint()
        min_w = max(520, hint.width())
        dock_w = max(min_w, target_w)
        dock_x = target_x + (target_w - dock_w) // 2
        dock_y = target_y + target_h + 3
        dock_h = max(68, hint.height())

        try:
            screen = QApplication.primaryScreen()
            if screen:
                avail = screen.availableGeometry()
                # Kiểm tra va chạm Taskbar: Nếu tràn quá đáy màn hình máy tính
                if dock_y + dock_h > avail.bottom():
                    if target_y - dock_h - 3 >= avail.top():
                        dock_y = target_y - dock_h - 3
                    else:
                        dock_y = max(avail.top(), avail.bottom() - dock_h)
                # Giữ dock trong khung màn hình
                if dock_x < avail.left():
                    dock_x = avail.left()
                elif dock_x + dock_w > avail.right():
                    dock_x = avail.right() - dock_w
        except Exception:
            pass

        cur = self.geometry()
        if (cur.x() != dock_x or cur.y() != dock_y or
            cur.width() != dock_w or cur.height() != dock_h):
            self.setGeometry(dock_x, dock_y, dock_w, dock_h)

    def update_scan_ui_state(self, is_scanning):
        """Cập nhật hiển thị tầng 2 và nút khi chuyển đổi trạng thái soi XML."""
        self.filter_container.setVisible(is_scanning)
        self.lbl_device.setVisible(not is_scanning)
        self.btn_cancel.setVisible(is_scanning)
        self.btn_draw.setVisible(is_scanning)
        self.btn_grid.setVisible(is_scanning)
        self.btn_scan.setText("🔄 Quét lại (F5)" if is_scanning else "🔍 Soi XML")
        if not is_scanning and hasattr(self.overlay, "is_drawing_container") and self.overlay.is_drawing_container:
            self.overlay.toggle_drawing_container()
        if self.overlay and self.overlay.target_hwnd:
            rect = get_client_rect_screen(self.overlay.target_hwnd)
            if rect:
                self.sync_position(*rect)

    def set_device_name(self, name):
        """Cập nhật định danh thiết bị hiển thị."""
        if name:
            display_name = name if len(name) <= 24 else name[:22] + "..."
            new_text = f"● {display_name}"
        else:
            new_text = "● Thiết bị"
        if self.lbl_device.text() != new_text:
            self.lbl_device.setText(new_text)

    def keyPressEvent(self, event):
        """Chuyển tiếp phím tắt lên lớp Overlay xử lý."""
        self.overlay.keyPressEvent(event)

    def closeEvent(self, event):
        """Đóng ứng dụng nếu đóng thanh dock."""
        self.overlay.close_application()
        event.accept()


class TransparentOverlay(QWidget):
    export_finished = Signal(bool, str)

    def __init__(self, target_title="QtScrcpy", device_serial=None, demo_mode=False):
        super().__init__()
        self.target_title = target_title
        self.device_serial = device_serial
        self.demo_mode = demo_mode
        self.target_hwnd = None
        self.matched_title = ""
        self.adb_terminal_dialog = None
        self.is_recording_macro = False
        self.recorded_steps = []
        self.current_recording_name = ""
        self.macro_default_delay_ms = 150
        self.macro_manager_dialog = None
        self.active_macro_name = ""
        self.macro_playback_worker = None
        self.is_playing_macro = False
        self.current_playing_step = 0
        self.total_playing_steps = 0
        self.playback_highlight_coord = None
        self.is_recording_flow = False
        self.flow_watcher_thread = None
        self.flow_settings_dialog = None
        self.flow_screens_count = 0
        self.recorder_settings = load_recorder_settings()
        self.export_finished.connect(self._on_export_finished)

        # Trạng thái ứng dụng
        self.is_scanning = False
        self.elements = []
        self.phone_width = 1080
        self.phone_height = 2400
        self.status_message = "Sẵn sàng"
        self.hovered_element = None
        self.hovered_grid_cell = None  # (elem, r, c)

        # Quản lý khung tùy chỉnh do người dùng tự vẽ (#Container01, ...)
        self.is_drawing_container = False
        self.is_mouse_dragging_box = False
        self.draw_start_pos = None
        self.draw_current_pos = None
        self.custom_containers = []
        self.container_counter = 0

        # Hiệu ứng thị giác khi click chuột
        self.click_effect_box = None
        self.click_effect_cell = None  # (elem, r, c)
        self.click_effect_timer = QTimer(self)
        self.click_effect_timer.setSingleShot(True)
        self.click_effect_timer.timeout.connect(self._clear_click_effect)

        # Hiệu ứng nhấp nháy chậm của Cursor trong ô nhập liệu (700ms)
        self.cursor_blink_visible = True
        self.cursor_blink_timer = QTimer(self)
        self.cursor_blink_timer.timeout.connect(self._toggle_cursor_blink)
        self.cursor_blink_timer.start(700)

        # Biến Scale
        self.scale = 1.0
        self.offset_x = 0.0
        self.offset_y = 0.0
        self.video_w = 0.0
        self.video_h = 0.0

        # Khởi tạo kết nối Android & Giao diện
        self.device = None
        self.init_android_device()
        self.init_window_flags()
        self.init_ui_components()

        # Timer bám đuôi cửa sổ QtScrcpy (50ms/lần)
        self.track_timer = QTimer(self)
        self.track_timer.timeout.connect(self.track_qtscrcpy)
        self.track_timer.start(50)

        self.scanner_worker = None
        self.table_picker_popup = None

    def init_android_device(self):
        """Khởi tạo kết nối uiautomator2 tới điện thoại."""
        if self.demo_mode:
            self.phone_width = 1080
            self.phone_height = 2400
            self.status_message = "Chế độ Demo: Mô phỏng điện thoại 1080x2400"
            print(f"[DEMO] {self.status_message}")
            return

        if not HAVE_U2:
            self.status_message = "Chưa cài đặt uiautomator2! Hãy chạy: pip install uiautomator2"
            print(f"[CẢNH BÁO] {self.status_message}")
            return

        try:
            if not self.device_serial:
                connected = get_connected_serials()
                if connected:
                    self.device_serial = connected[0]
                    print(f"[ADB] Tự động chọn thiết bị: {self.device_serial}")

            if self.device_serial:
                self.device = u2.connect(self.device_serial)
            else:
                self.device = u2.connect()

            w, h = self.device.window_size()
            self.phone_width = w
            self.phone_height = h
            self.status_message = f"Đã kết nối ({w}x{h})"
            print(f"[ADB] Kết nối thành công! Thiết bị: {self.device_serial or 'Mặc định'}, Độ phân giải: {w}x{h}")
        except Exception as e:
            self.status_message = f"Chưa kết nối ADB: {str(e)}"
            print(f"[ADB LỖI] {self.status_message}")

    def init_window_flags(self):
        """Thiết lập cửa sổ không viền, trong suốt, luôn trên cùng."""
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setMouseTracking(True)

    def init_ui_components(self):
        """Khởi tạo thanh điều khiển ngoại vi (External Control Dock) nằm bên ngoài màn hình điện thoại."""
        # Khởi tạo cửa sổ Dock điều khiển độc lập
        self.dock = ExternalControlDock(overlay=self)

        # Trỏ các biến nút và nhãn sang cửa sổ Dock để bảo toàn 100% logic cũ
        self.btn_scan = self.dock.btn_scan
        self.btn_cancel = self.dock.btn_cancel
        self.btn_adb = self.dock.btn_adb
        self.btn_macro = self.dock.btn_macro
        self.btn_flow = self.dock.btn_flow
        self.btn_rec_settings = self.dock.btn_rec_settings
        self.btn_export = self.dock.btn_export
        self.btn_draw = self.dock.btn_draw
        self.btn_grid = self.dock.btn_grid
        self.btn_exit = self.dock.btn_exit
        self.lbl_status = self.dock.lbl_status
        self.lbl_device = self.dock.lbl_device

        # Bộ lọc phần tử trên tầng 2 của Dock
        self.filter_bar = self.dock.filter_container
        self.chk_clickable = self.dock.chk_clickable
        self.chk_input = self.dock.chk_input
        self.chk_text = self.dock.chk_text
        self.chk_keypad = self.dock.chk_keypad
        self.btn_filter_all = self.dock.btn_filter_all
        self.lbl_filter_count = self.dock.lbl_filter_count

        # Bí danh tương thích
        self.bottom_container = self.dock
        self.bottom_bar = self.dock.main_frame

        # Hiển thị dock
        self.dock.show()
        self.update_click_through_mask()

    def open_adb_terminal(self):
        """Mở hoặc hiển thị lại cửa sổ dòng lệnh ADB nhanh cô lập riêng cho thiết bị này."""
        if self.adb_terminal_dialog is None:
            self.adb_terminal_dialog = AdbCommandDialog(
                overlay=self,
                device_serial=self.device_serial,
                demo_mode=self.demo_mode
            )
        else:
            self.adb_terminal_dialog.update_device_serial(self.device_serial)

        self.adb_terminal_dialog.show()
        self.adb_terminal_dialog.raise_()
        self.adb_terminal_dialog.activateWindow()

    # =======================================================================
    # XỬ LÝ MACRO: GHI VÀ PHÁT LẠI CHUỖI THAO TÁC (ACTION SEQUENCE AUTOMATION)
    # =======================================================================

    # =======================================================================
    # XỬ LÝ GHI CHUỖI MÀN HÌNH XML TỰ ĐỘNG (XML FLOW RECORDER)
    # =======================================================================

    def open_recorder_settings(self):
        """Mở cửa sổ cài đặt thông số chi tiết XML Flow Recorder."""
        if self.flow_settings_dialog is None:
            self.flow_settings_dialog = XmlRecorderSettingsDialog(overlay=self)
        self.flow_settings_dialog.show()
        self.flow_settings_dialog.raise_()
        self.flow_settings_dialog.activateWindow()

    def toggle_flow_recording(self):
        """Bật/Tắt chế độ tự động ghi chuỗi màn hình XML."""
        if self.is_recording_flow:
            self.stop_flow_recording()
        else:
            self.start_flow_recording()

    def start_flow_recording(self):
        """Khởi động luồng tự động phát hiện thay đổi màn hình."""
        if self.is_recording_flow:
            return

        self.recorder_settings = load_recorder_settings()
        self.is_recording_flow = True
        self.flow_screens_count = 0
        self.btn_flow.setText("⏹ Dừng Flow (0 màn)")
        self.btn_flow.setObjectName("BtnFlowRecording")
        self.btn_flow.setStyle(self.btn_flow.style())
        self.lbl_status.setText("🔴 [FLOW REC] Đang theo dõi thay đổi màn hình...")

        self.flow_watcher_thread = XmlFlowWatcherThread(
            device=self.device,
            target_serial=self.device_serial,
            settings=self.recorder_settings,
            demo_mode=self.demo_mode
        )

        def on_new_screen(step_idx, xml_path, act):
            self.flow_screens_count = step_idx
            self.btn_flow.setText(f"⏹ Dừng ({step_idx} màn)")
            self.lbl_status.setText(f"📸 [FLOW REC] Màn {step_idx}: [{act}] -> Đã lưu XML!")
            self.update()

        def on_status_msg(msg):
            self.lbl_status.setText(msg)

        def on_finished(total, folder):
            self.is_recording_flow = False
            self.btn_flow.setText("🔴 Flow XML")
            self.btn_flow.setObjectName("BtnFlow")
            self.btn_flow.setStyle(self.btn_flow.style())
            self.lbl_status.setText(f"✅ Đã ghi xong {total} màn hình vào: {os.path.basename(folder)}")
            self.update()
            if total > 0 and self.recorder_settings.get("auto_open_folder_on_stop", True):
                try:
                    if os.path.isdir(folder):
                        os.startfile(folder)
                except Exception:
                    pass

        self.flow_watcher_thread.new_screen_detected.connect(on_new_screen)
        self.flow_watcher_thread.recording_status.connect(on_status_msg)
        self.flow_watcher_thread.recording_finished.connect(on_finished)
        self.flow_watcher_thread.start()
        self.update()

    def stop_flow_recording(self):
        """Dừng luồng ghi chuỗi màn hình XML."""
        if not self.is_recording_flow:
            return

        self.lbl_status.setText("⏳ Đang hoàn tất lưu trữ chuỗi màn hình XML...")
        if self.flow_watcher_thread:
            self.flow_watcher_thread.stop_recording()

    def open_macro_manager(self):
        """Mở cửa sổ quản lý và phát Macro."""
        if self.macro_manager_dialog is None:
            self.macro_manager_dialog = MacroManagerDialog(overlay=self)
        self.macro_manager_dialog.show()
        self.macro_manager_dialog.raise_()
        self.macro_manager_dialog.activateWindow()

    def start_recording_macro(self, name):
        """Bắt đầu ghi lại chuỗi thao tác."""
        self.is_recording_macro = True
        self.current_recording_name = name
        self.recorded_steps = []
        self.lbl_status.setText(f"🔴 [REC] Đang ghi Macro '{name}'... Bấm phím số hoặc nút trên màn hình!")
        self.update()

    def stop_recording_macro(self):
        """Dừng ghi và lưu macro vào macros.json."""
        self.is_recording_macro = False
        name = self.current_recording_name or "PIN_Shopee"
        macros = load_all_macros()
        macros[name] = {
            "name": name,
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "default_delay_ms": self.macro_default_delay_ms,
            "steps": self.recorded_steps
        }
        save_all_macros(macros)
        self.active_macro_name = name
        count = len(self.recorded_steps)
        self.lbl_status.setText(f"✅ Đã lưu Macro '{name}' ({count} bước)!")
        self.update()
        return name, count

    def play_macro(self, name=None, on_finished_cb=None):
        """Phát lại chuỗi thao tác của Macro."""
        if self.is_playing_macro:
            self.lbl_status.setText("⚠️ Đang có một Macro đang phát!")
            return

        macro_name = name or self.active_macro_name
        macros = load_all_macros()
        if not macro_name or macro_name not in macros:
            if macros:
                macro_name = list(macros.keys())[0]
                self.active_macro_name = macro_name
            else:
                self.lbl_status.setText("👉 Chưa có Macro nào. Bấm [🎬 Macro] để ghi!")
                self.open_macro_manager()
                return

        m_data = macros[macro_name]
        steps = m_data.get("steps", [])
        if not steps:
            self.lbl_status.setText(f"❌ Macro '{macro_name}' không có bước nào!")
            return

        self.is_playing_macro = True
        self.total_playing_steps = len(steps)
        self.current_playing_step = 0
        self.lbl_status.setText(f"▶ Đang phát Macro '{macro_name}' ({len(steps)} bước)...")

        self.macro_playback_worker = MacroPlaybackWorker(
            steps=steps,
            device=self.device,
            target_serial=self.device_serial,
            demo_mode=self.demo_mode,
            default_delay_ms=m_data.get("default_delay_ms", 150)
        )

        def on_step_started(idx, total, s):
            self.current_playing_step = idx + 1
            self.playback_highlight_coord = (s.get("x", 0), s.get("y", 0))
            self.lbl_status.setText(f"▶ Phát Macro '{macro_name}': Bước {idx+1}/{total} -> {s.get('label', '')}")
            self.update()

        def on_step_finished(idx, total):
            self.playback_highlight_coord = None
            self.update()

        def on_done(success, msg):
            self.is_playing_macro = False
            self.playback_highlight_coord = None
            self.lbl_status.setText(f"✅ {msg}" if success else f"⚠️ {msg}")
            self.update()
            if on_finished_cb:
                on_finished_cb(success, msg)

        self.macro_playback_worker.step_started.connect(on_step_started)
        self.macro_playback_worker.step_finished.connect(on_step_finished)
        self.macro_playback_worker.playback_done.connect(on_done)
        self.macro_playback_worker.start()

    def close_application(self):
        """Đóng hoàn toàn ứng dụng Python Overlay."""
        print("[THOÁT] Đóng ứng dụng Overlay theo yêu cầu người dùng.")
        self.track_timer.stop()
        if hasattr(self, 'cursor_blink_timer'):
            self.cursor_blink_timer.stop()
        if hasattr(self, 'flow_watcher_thread') and self.flow_watcher_thread:
            self.flow_watcher_thread.stop()
        if hasattr(self, 'dock') and self.dock:
            self.dock.close()
        if hasattr(self, 'adb_terminal_dialog') and self.adb_terminal_dialog:
            self.adb_terminal_dialog.close()
        if hasattr(self, 'macro_manager_dialog') and self.macro_manager_dialog:
            self.macro_manager_dialog.close()
        if hasattr(self, 'macro_playback_worker') and self.macro_playback_worker:
            self.macro_playback_worker.cancel()
        self.hide()
        QApplication.quit()

    def closeEvent(self, event):
        self.close_application()
        event.accept()

    # =======================================================================
    # BỘ LỌC PHẦN TỬ & MENU NGỮ CẢNH (AUTOMATION HELPER & SELECTOR GENERATOR)
    # =======================================================================

    def get_filtered_elements(self):
        """Trả về danh sách phần tử sau khi áp dụng bộ lọc giao diện."""
        if not self.elements:
            return []

        if getattr(self, "show_raw_all_elements", False):
            return self.elements

        show_clickable = self.chk_clickable.isChecked()
        show_input = self.chk_input.isChecked()
        show_text = self.chk_text.isChecked()
        show_keypad = getattr(self, "chk_keypad", None) and self.chk_keypad.isChecked()

        # Nếu đang lọc Bàn phím ảo:
        if show_keypad:
            keypad_elem_ids = {id(e) for e in self.detect_keyboard_regions()}
            filtered = []
            for elem in self.elements:
                if elem.get("is_custom") or elem.get("grid") or id(elem) in keypad_elem_ids:
                    filtered.append(elem)
            return filtered

        # Nếu cả 3 đều tắt -> Hiển thị tất cả
        if not show_clickable and not show_input and not show_text:
            return self.elements

        filtered = []
        for elem in self.elements:
            # Khung tự vẽ của người dùng hoặc khung đã chia lưới LUÔN LUÔN hiển thị
            if elem.get("is_custom") or elem.get("grid"):
                filtered.append(elem)
                continue

            match = False
            if show_clickable and elem.get("clickable"):
                match = True
            elif show_input and elem.get("is_input"):
                match = True
            elif show_text and (elem.get("text") or elem.get("desc")):
                match = True

            if match:
                filtered.append(elem)

        return filtered

    def on_filter_changed(self):
        """Cập nhật lại danh sách phần tử hiển thị và vẽ lại giao diện."""
        filtered = self.get_filtered_elements()
        self.lbl_filter_count.setText(f"({len(filtered)}/{len(self.elements)})")
        if getattr(self, "show_raw_all_elements", False):
            self.btn_filter_all.setText("Đang hiện tất cả")
            self.btn_filter_all.setStyleSheet("background-color: #0284C7; color: #FFFFFF;")
        else:
            self.btn_filter_all.setText("Tất cả")
            self.btn_filter_all.setStyleSheet("")
        self.update()

    def on_filter_show_all_clicked(self):
        """Chuyển đổi nhanh giữa hiển thị bộ lọc và hiển thị tất cả phần tử."""
        all_checked = self.chk_clickable.isChecked() and self.chk_input.isChecked() and self.chk_text.isChecked()
        if all_checked:
            self.show_raw_all_elements = not getattr(self, "show_raw_all_elements", False)
        else:
            self.show_raw_all_elements = False
            self.chk_clickable.setChecked(True)
            self.chk_input.setChecked(True)
            self.chk_text.setChecked(True)
            if hasattr(self, "chk_keypad") and self.chk_keypad:
                self.chk_keypad.setChecked(False)
        self.on_filter_changed()

    def detect_keyboard_regions(self):
        """
        Thuật toán tự động tìm và nhận diện vùng bàn phím ảo (Virtual Keypad / PIN Pad):
        1. Quét tìm các node có chứa từ khóa bàn phím trong XML.
        2. Quét tìm các container có diện tích lớn ở nửa dưới màn hình (y1 >= 38% phone_h).
        3. Bao gồm các #Container người dùng đã tự vẽ hoặc đã chia lưới.
        """
        candidates = []
        phone_w = self.phone_width
        phone_h = self.phone_height

        keywords = [
            "keyboard", "keypad", "pin", "number", "num", "pass", "digit",
            "dialpad", "softinput", "input_view", "bàn phím", "ban phim", "secure"
        ]

        for elem in self.elements:
            if elem.get("is_custom"):
                candidates.append((elem, 100))
                continue

            if elem.get("grid"):
                candidates.append((elem, 90))
                continue

            score = 0
            text_all = f"{elem.get('res_id', '')} {elem.get('desc', '')} {elem.get('label', '')} {elem.get('class', '')}".lower()

            for kw in keywords:
                if kw in text_all:
                    score += 30

            is_lower_half = elem.get("y1", 0) >= phone_h * 0.38
            has_good_width = elem.get("width", 0) >= phone_w * 0.5
            has_good_height = elem.get("height", 0) >= phone_h * 0.18

            if is_lower_half and has_good_width and has_good_height:
                score += 40

            if score >= 40:
                candidates.append((elem, score))

        candidates.sort(key=lambda x: x[1], reverse=True)
        return [c[0] for c in candidates]

    def auto_detect_and_select_keyboard(self):
        """Tự động tìm kiếm vùng bàn phím ảo và gợi ý chia lưới."""
        if not self.is_scanning:
            self.enter_scan_mode()

        keyboards = self.detect_keyboard_regions()
        if keyboards:
            target = keyboards[0]
            self.hovered_element = target
            self.click_effect_box = target
            self.lbl_status.setText(f"🎯 Đã phát hiện vùng bàn phím: '{target['label']}'. Mở bảng chia lưới...")
            self.update()
            self.open_table_picker_for_element(target)
        else:
            self.lbl_status.setText("💡 Không tìm thấy node bàn phím trong XML. Hãy kéo chuột để vẽ khung tự tạo!")
            self.toggle_drawing_container()

    def toggle_drawing_container(self):
        """Bật/Tắt chế độ kéo chuột vẽ khung Container bàn phím ảo mới (#Container01)."""
        if not self.is_scanning:
            self.enter_scan_mode()

        self.is_drawing_container = not getattr(self, "is_drawing_container", False)
        if self.is_drawing_container:
            self.setCursor(Qt.CrossCursor)
            self.btn_draw.setText("❌ Hủy vẽ (ESC)")
            self.btn_draw.setObjectName("BtnDrawActive")
            self.btn_draw.setStyle(self.btn_draw.style())
            next_name = f"#Container{self.container_counter + 1:02d}"
            self.lbl_status.setText(f"✏️ [VẼ KHUNG] Giữ chuột trái và kéo thả để tạo {next_name}...")
        else:
            self.setCursor(Qt.ArrowCursor)
            self.is_mouse_dragging_box = False
            self.draw_start_pos = None
            self.draw_current_pos = None
            self.btn_draw.setText("✏️ Vẽ Khung")
            self.btn_draw.setObjectName("BtnDraw")
            self.btn_draw.setStyle(self.btn_draw.style())
            self.lbl_status.setText("Đã thoát chế độ vẽ khung.")
        self.update()

    def remove_custom_container(self, elem):
        """Xóa bỏ một khung container tự tạo."""
        name = elem.get("label", "Container")
        if elem in self.custom_containers:
            self.custom_containers.remove(elem)
        if elem in self.elements:
            self.elements.remove(elem)
        if self.hovered_element == elem:
            self.hovered_element = None
        if self.click_effect_box == elem:
            self.click_effect_box = None
        self.lbl_status.setText(f"🗑 Đã xóa {name} thành công.")
        self.on_filter_changed()

    def clear_all_custom_containers(self):
        """Xóa toàn bộ các khung container tự tạo."""
        count = len(self.custom_containers)
        for c in list(self.custom_containers):
            if c in self.elements:
                self.elements.remove(c)
        self.custom_containers.clear()
        self.hovered_element = None
        self.click_effect_box = None
        self.lbl_status.setText(f"🗑 Đã xóa toàn bộ {count} khung tự vẽ.")
        self.on_filter_changed()

    def _on_switch_overlapping_element(self, target, global_pos, overlapping_elements):
        """Chuyển đổi sang chọn một khung lồng nhau khác tại cùng tọa độ click."""
        self.hovered_element = target
        self.click_effect_box = target
        self.update()
        self.open_context_menu_for_element(target, global_pos, overlapping_elements)

    def open_context_menu_empty_area(self, global_pos):
        """Menu ngữ cảnh khi nhấp chuột phải vào khoảng trống ngoài phần tử."""
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #0F172A;
                color: #F8FAFC;
                border: 1px solid #00F0FF;
                border-radius: 6px;
                padding: 4px;
                font-family: 'Segoe UI', Tahoma, sans-serif;
                font-size: 11px;
            }
            QMenu::item {
                padding: 6px 18px 6px 10px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background-color: #0284C7;
                color: #FFFFFF;
            }
            QMenu::separator {
                height: 1px;
                background-color: #334155;
                margin: 4px 6px;
            }
        """)

        act_title = QAction("📱 Màn hình điện thoại", menu)
        act_title.setEnabled(False)
        menu.addAction(act_title)
        menu.addSeparator()

        act_draw = QAction("✏️ Vẽ khung Container mới (Phím F9)...", menu)
        act_draw.triggered.connect(self.toggle_drawing_container)
        menu.addAction(act_draw)

        act_find_kb = QAction("🔍 Tự động tìm vùng bàn phím ảo (Ctrl+K)...", menu)
        act_find_kb.triggered.connect(self.auto_detect_and_select_keyboard)
        menu.addAction(act_find_kb)

        if self.custom_containers:
            act_clear_all = QAction(f"🗑 Xóa toàn bộ {len(self.custom_containers)} khung tự vẽ", menu)
            act_clear_all.triggered.connect(self.clear_all_custom_containers)
            menu.addAction(act_clear_all)

        menu.addSeparator()

        act_rescan = QAction("🔄 Quét lại XML (F5)", menu)
        act_rescan.triggered.connect(self.toggle_scan_mode)
        menu.addAction(act_rescan)

        act_exit = QAction("❌ Thoát chế độ soi (ESC)", menu)
        act_exit.triggered.connect(self.exit_scan_mode)
        menu.addAction(act_exit)

        menu.exec_(global_pos)

    def open_context_menu_for_element(self, elem, global_pos, overlapping_elements=None):
        """Hiển thị menu ngữ cảnh chuột phải: Copy u2, XPath, Tọa độ, Chia lưới bàn phím, Đổi khung lồng nhau."""
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #0F172A;
                color: #F8FAFC;
                border: 1px solid #00F0FF;
                border-radius: 6px;
                padding: 4px;
                font-family: 'Segoe UI', Tahoma, sans-serif;
                font-size: 11px;
            }
            QMenu::item {
                padding: 6px 18px 6px 10px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background-color: #0284C7;
                color: #FFFFFF;
            }
            QMenu::separator {
                height: 1px;
                background-color: #334155;
                margin: 4px 6px;
            }
        """)

        # Tiêu đề hiển thị tên phần tử
        label_head = elem.get("label", "Phần tử")
        if elem.get("is_custom"):
            label_head = f"🏷 {label_head} (Khung tự tạo)"
        elif len(label_head) > 28:
            label_head = label_head[:25] + "..."
        act_header = QAction(f"📌 {label_head}", menu)
        act_header.setEnabled(False)
        menu.addAction(act_header)

        menu.addSeparator()

        # 1. Chia lưới bàn phím ảo kiểu Word
        act_grid = QAction("📐 Chia lưới bàn phím ảo (Word-Style 4×3)...", menu)
        act_grid.triggered.connect(lambda: self.open_table_picker_for_element(elem))
        menu.addAction(act_grid)

        # Nếu là khung tự vẽ -> Thêm nút xóa riêng
        if elem.get("is_custom"):
            act_del_this = QAction(f"🗑 Xóa khung {elem.get('label', '')}", menu)
            act_del_this.triggered.connect(lambda: self.remove_custom_container(elem))
            menu.addAction(act_del_this)

        # 2. Submenu chọn các khung lồng nhau nếu có nhiều khung đè lên nhau tại vị trí click
        if overlapping_elements and len(overlapping_elements) > 1:
            sub_overlap = menu.addMenu(f"🎯 Chọn khung khác tại vị trí này ({len(overlapping_elements)} khung)...")
            sub_overlap.setStyleSheet(menu.styleSheet())
            for oe in overlapping_elements:
                is_cur = (oe == elem)
                oe_prefix = "● [ĐANG CHỌN] " if is_cur else "○ "
                oe_lbl = oe.get("label", "Khung")[:20]
                oe_dim = f"{oe.get('width', 0)}x{oe.get('height', 0)}"
                act_pick = QAction(f"{oe_prefix}[{oe_dim}] {oe_lbl}", sub_overlap)
                if not is_cur:
                    act_pick.triggered.connect(lambda checked, target=oe: self._on_switch_overlapping_element(target, global_pos, overlapping_elements))
                else:
                    act_pick.setEnabled(False)
                sub_overlap.addAction(act_pick)

        menu.addSeparator()

        # Xây dựng các chuỗi selector
        res_id = elem.get("res_id", "")
        text = elem.get("text", "")
        desc = elem.get("desc", "")
        cls_name = elem.get("class", "android.view.View")
        cx = elem.get("center_x", 0)
        cy = elem.get("center_y", 0)

        # 3. uiautomator2 selector
        if res_id:
            u2_code = f'd(resourceId="{res_id}")'
        elif text:
            u2_code = f'd(text="{text}")'
        elif desc:
            u2_code = f'd(description="{desc}")'
        else:
            u2_code = f'd(className="{cls_name}")'

        act_u2 = QAction(f"📋 Copy uiautomator2 selector: {u2_code[:35]}...", menu)
        act_u2.setToolTip(u2_code)
        act_u2.triggered.connect(lambda: self._copy_to_clipboard(u2_code, "uiautomator2 selector"))
        menu.addAction(act_u2)

        # 4. XPath selector
        if res_id:
            xpath_code = f'//{cls_name}[@resource-id="{res_id}"]'
        elif text:
            xpath_code = f'//{cls_name}[@text="{text}"]'
        elif desc:
            xpath_code = f'//{cls_name}[@content-desc="{desc}"]'
        else:
            xpath_code = f'//{cls_name}[@bounds="[{elem.get("x1",0)},{elem.get("y1",0)}][{elem.get("x2",0)},{elem.get("y2",0)}]"'

        act_xpath = QAction(f"📋 Copy XPath: {xpath_code[:35]}...", menu)
        act_xpath.setToolTip(xpath_code)
        act_xpath.triggered.connect(lambda: self._copy_to_clipboard(xpath_code, "XPath"))
        menu.addAction(act_xpath)

        # 5. Coordinates click
        coord_code = f"d.click({cx}, {cy})"
        act_coord = QAction(f"📍 Copy Tọa độ click: {coord_code}", menu)
        act_coord.triggered.connect(lambda: self._copy_to_clipboard(coord_code, "Tọa độ d.click"))
        menu.addAction(act_coord)

        menu.addSeparator()

        # 6. Các hành động hỗ trợ Bàn phím & Vẽ khung tùy chỉnh
        act_draw = QAction("✏️ Vẽ khung Container mới (Phím F9)...", menu)
        act_draw.triggered.connect(self.toggle_drawing_container)
        menu.addAction(act_draw)

        act_find_kb = QAction("🔍 Tự động tìm vùng bàn phím ảo (Ctrl+K)...", menu)
        act_find_kb.triggered.connect(self.auto_detect_and_select_keyboard)
        menu.addAction(act_find_kb)

        if self.custom_containers:
            act_clear_all = QAction(f"🗑 Xóa toàn bộ {len(self.custom_containers)} khung tự vẽ", menu)
            act_clear_all.triggered.connect(self.clear_all_custom_containers)
            menu.addAction(act_clear_all)

        menu.addSeparator()

        # 7. Chi tiết thuộc tính phần tử
        act_info = QAction("ℹ️ Xem đầy đủ thuộc tính...", menu)
        act_info.triggered.connect(lambda: self._show_element_properties_dialog(elem))
        menu.addAction(act_info)

        menu.exec_(global_pos)

    def _copy_to_clipboard(self, text_val, label_type):
        clipboard = QApplication.clipboard()
        clipboard.setText(text_val)
        self.lbl_status.setText(f"📋 Đã copy {label_type}: {text_val}")
        print(f"[CLIPBOARD] Đã copy {label_type}: {text_val}")

    def _show_element_properties_dialog(self, elem):
        """Hiển thị hộp thoại chi tiết thuộc tính XML của phần tử."""
        dlg = QDialog(self)
        dlg.setWindowTitle(f"Thuộc tính phần tử - {elem.get('label', '')}")
        dlg.resize(480, 360)
        dlg.setStyleSheet("""
            QDialog {
                background-color: #0F172A;
                color: #F8FAFC;
                font-family: 'Consolas', monospace;
            }
            QPlainTextEdit {
                background-color: #090D16;
                color: #38BDF8;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 8px;
                font-size: 11px;
            }
            QPushButton {
                background-color: #0284C7;
                color: #FFFFFF;
                border: none;
                border-radius: 4px;
                padding: 6px 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #0369A1;
            }
        """)
        layout = QVBoxLayout(dlg)
        txt = QPlainTextEdit(dlg)
        txt.setReadOnly(True)

        props = [
            f"Label:       {elem.get('label', '')}",
            f"Class:       {elem.get('class', '')}",
            f"Resource-ID: {elem.get('res_id', '')}",
            f"Text:        {elem.get('text', '')}",
            f"Desc:        {elem.get('desc', '')}",
            f"Bounds:      [{elem.get('x1', 0)},{elem.get('y1', 0)}][{elem.get('x2', 0)},{elem.get('y2', 0)}]",
            f"Kích thước:  {elem.get('width', 0)} x {elem.get('height', 0)} px",
            f"Tâm (x, y):  ({elem.get('center_x', 0)}, {elem.get('center_y', 0)})",
            f"Clickable:   {elem.get('clickable', False)}",
            f"Is Input:    {elem.get('is_input', False)}",
            f"Password:    {elem.get('password', False)}",
            f"Focused:     {elem.get('focused', False)}",
            f"----------------------------------------",
            f"u2 Selector: d(resourceId='{elem.get('res_id', '')}')",
            f"XPath:       //{elem.get('class', '')}[@resource-id='{elem.get('res_id', '')}']",
            f"d.click:     d.click({elem.get('center_x', 0)}, {elem.get('center_y', 0)})",
        ]
        txt.setPlainText("\n".join(props))
        layout.addWidget(txt)

        btn_box = QHBoxLayout()
        btn_copy_all = QPushButton("Copy toàn bộ", dlg)
        btn_copy_all.clicked.connect(lambda: self._copy_to_clipboard("\n".join(props), "toàn bộ thuộc tính"))
        btn_close = QPushButton("Đóng", dlg)
        btn_close.clicked.connect(dlg.close)
        btn_box.addWidget(btn_copy_all)
        btn_box.addWidget(btn_close)
        layout.addLayout(btn_box)

        dlg.exec_()


    # =======================================================================
    # BÁM ĐUÔI CỬA SỔ QTSCRCPY (TRACKING LOGIC)
    # =======================================================================

    def track_qtscrcpy(self):
        """Tìm và đồng bộ vị trí, kích thước với cửa sổ chia sẻ màn hình điện thoại."""
        ensure_desktop_attached()

        # 1. Kiểm tra nhanh nếu HWND đã tìm được trước đó vẫn còn tồn tại và hiển thị
        is_current_valid = False
        if self.target_hwnd:
            if user32.IsWindow(self.target_hwnd) and user32.IsWindowVisible(self.target_hwnd) and not user32.IsIconic(self.target_hwnd):
                is_current_valid = True

        if not is_current_valid:
            hwnd, title = find_target_window(self.target_title, self.device_serial)
            self.target_hwnd = hwnd
            self.matched_title = title
        else:
            title_len = user32.GetWindowTextLengthW(self.target_hwnd)
            if title_len > 0:
                tbuff = ctypes.create_unicode_buffer(title_len + 1)
                user32.GetWindowTextW(self.target_hwnd, tbuff, title_len + 1)
                self.matched_title = tbuff.value

        if not self.target_hwnd:
            if self.isVisible():
                self.hide()
            return

        # Tự động cập nhật kết nối nếu người dùng chuyển sang cửa sổ Phone-<serial> khác
        if not self.demo_mode and self.matched_title and self.matched_title.startswith("Phone-"):
            extracted_serial = self.matched_title.replace("Phone-", "").strip()
            if extracted_serial and extracted_serial != self.device_serial:
                self.device_serial = extracted_serial
                print(f"[ADB] Tự động phát hiện serial từ cửa sổ: {self.device_serial}")
                self.init_android_device()
                if hasattr(self, 'adb_terminal_dialog') and self.adb_terminal_dialog:
                    self.adb_terminal_dialog.update_device_serial(self.device_serial)

        rect = get_client_rect_screen(self.target_hwnd)
        if not rect:
            if self.isVisible():
                self.hide()
            if hasattr(self, 'dock') and self.dock and self.dock.isVisible():
                self.dock.hide()
            return

        target_x, target_y, target_w, target_h = rect

        current_geo = self.geometry()
        geo_changed = (
            current_geo.x() != target_x or
            current_geo.y() != target_y or
            current_geo.width() != target_w or
            current_geo.height() != target_h
        )

        if geo_changed:
            self.setGeometry(target_x, target_y, target_w, target_h)
            self.update_click_through_mask()
            if self.is_scanning and self.elements:
                self.update()

        # Cập nhật vị trí Dock bám dính ngay dưới cửa sổ QtScrcpy
        if hasattr(self, 'dock') and self.dock:
            if geo_changed or not self.dock.isVisible():
                self.dock.sync_position(target_x, target_y, target_w, target_h)
            self.dock.set_device_name(self.matched_title or self.device_serial)
            if not self.dock.isVisible():
                self.dock.show()

        # Overlay trên màn hình điện thoại chỉ hiển thị khi soi hoặc ghi/phát macro/flow
        need_overlay = (
            self.is_scanning or
            getattr(self, "is_recording_macro", False) or
            getattr(self, "is_playing_macro", False) or
            getattr(self, "is_recording_flow", False)
        )
        if need_overlay:
            if not self.isVisible():
                self.show()
        else:
            if self.isVisible():
                self.hide()

    # =======================================================================
    # CƠ CHẾ CLICK-THROUGH (XUYÊN THẤU CHUỘT)
    # =======================================================================

    def update_click_through_mask(self):
        """
        Khi is_scanning = False: Ẩn Overlay màn hình, giải phóng 100% diện tích cho QtScrcpy.
        Khi is_scanning = True: Kích hoạt Overlay toàn màn hình để tương tác với các phần tử XML.
        """
        need_overlay = (
            self.is_scanning or
            getattr(self, "is_recording_macro", False) or
            getattr(self, "is_playing_macro", False) or
            getattr(self, "is_recording_flow", False)
        )
        if need_overlay:
            self.clearMask()
            if not self.isVisible():
                self.show()
        else:
            self.clearMask()
            self.hide()

    def _toggle_cursor_blink(self):
        """Hiệu ứng nhấp nháy chậm của Cursor trong ô nhập liệu."""
        self.cursor_blink_visible = not self.cursor_blink_visible
        if self.is_scanning:
            self.update()

    def _clear_click_effect(self):
        """Xóa hiệu ứng highlight nhấp nháy khi vừa bấm."""
        self.click_effect_box = None
        self.click_effect_cell = None
        if self.is_scanning:
            self.update()

    # =======================================================================
    # BẬT / TẮT THỦ CÔNG & QUÉT GIAO DIỆN XML
    # =======================================================================

    def toggle_scan_mode(self):
        """Bật hoặc quét lại giao diện XML."""
        self.enter_scan_mode()

    def enter_scan_mode(self):
        """Kích hoạt chế độ soi XML."""
        # 1. Đồng bộ ngay lập tức vị trí cửa sổ với QtScrcpy trước khi quét
        self.track_qtscrcpy()

        # 2. Xóa các phần tử cũ để không bị vẽ đè lệch vị trí trong lúc chờ quét XML
        self.elements = []
        self.hovered_element = None
        self.hovered_grid_cell = None
        self.click_effect_box = None
        self.click_effect_cell = None

        self.is_scanning = True
        if hasattr(self, 'dock') and self.dock:
            self.dock.update_scan_ui_state(True)
        self.btn_scan.setText("🔄 Đang quét...")
        self.btn_scan.setEnabled(False)
        self.lbl_status.setText("Đang trích xuất giao diện...")
        self.update_click_through_mask()
        self.update()

        self.scanner_worker = XMLScannerWorker(self.device, demo=self.demo_mode)
        self.scanner_worker.scan_success.connect(self.on_scan_success)
        self.scanner_worker.scan_failed.connect(self.on_scan_failed)
        self.scanner_worker.start()

    def exit_scan_mode(self):
        """TẮT THỦ CÔNG: Chỉ tắt khi bấm nút hoặc ấn phím ESC."""
        self.is_scanning = False
        self.elements = []
        self.hovered_element = None
        self.hovered_grid_cell = None
        self.click_effect_box = None
        self.click_effect_cell = None
        if hasattr(self, 'dock') and self.dock:
            self.dock.update_scan_ui_state(False)
        self.btn_scan.setEnabled(True)
        self.lbl_status.setText(f"Đã tắt. Đang dính: {self.matched_title or 'QtScrcpy'}")
        self.update_click_through_mask()
        self.update()

    def on_scan_success(self, elements, phone_w, phone_h):
        """Quét XML thành công."""
        # 1. Đồng bộ lại cửa sổ phòng khi người dùng di chuyển cửa sổ QtScrcpy trong khi quét
        self.track_qtscrcpy()

        # 2. Cập nhật kích thước và elements mới
        self.phone_width = phone_w
        self.phone_height = phone_h
        self.elements = elements

        # 3. Tính toán trước scale và pc_rect cho toàn bộ elements để vẽ chuẩn xác 100% ngay frame đầu tiên
        scale, off_x, off_y, vid_w, vid_h = self.calculate_scale_and_offsets()
        for elem in self.elements:
            box_x = int(off_x + elem["x1"] * scale)
            box_y = int(off_y + elem["y1"] * scale)
            box_w = int(elem["width"] * scale)
            box_h = int(elem["height"] * scale)
            elem["pc_rect"] = QRect(box_x, box_y, box_w, box_h)

        # Giữ lại các khung container tùy chỉnh (#Container01, ...) mà người dùng đã vẽ
        for c in reversed(self.custom_containers):
            box_x = int(off_x + c["x1"] * scale)
            box_y = int(off_y + c["y1"] * scale)
            box_w = int(c["width"] * scale)
            box_h = int(c["height"] * scale)
            c["pc_rect"] = QRect(box_x, box_y, box_w, box_h)
            if c not in self.elements:
                self.elements.insert(0, c)

        self.btn_scan.setText("🔄 Quét lại (F5)")
        self.btn_scan.setEnabled(True)
        self.lbl_status.setText(f"Đã tải {len(elements)} phần tử. Bấm liên tiếp thoải mái!")
        self.update()

    def on_scan_failed(self, error_msg):
        """Quét XML thất bại."""
        self.btn_scan.setText("🔍 Soi XML")
        self.btn_scan.setEnabled(True)
        self.lbl_status.setText(f"❌ {error_msg}")
        self.update()

    # =======================================================================
    # TRÍCH XUẤT FILE XML (CẢ TEXT LẪN LAYOUT ĐẦY ĐỦ) RA THƯ MỤC MẶC ĐỊNH
    # adb pull /sdcard/window_dump.xml %USERPROFILE%\Downloads\XMlExtracted
    # =======================================================================

    def export_xml_hierarchy(self):
        """Trích xuất file XML đầy đủ layout & text ra %USERPROFILE%\\Downloads\\XMlExtracted."""
        self.btn_export.setEnabled(False)
        self.btn_export.setText("⏳ Đang xuất...")
        self.lbl_status.setText("Đang trích xuất file XML...")
        Thread(target=self._export_xml_worker, daemon=True).start()

    def _on_export_finished(self, success, message):
        self.btn_export.setEnabled(True)
        self.btn_export.setText("📥 Xuất XML")
        self.lbl_status.setText(message)
        print(f"[XUẤT XML] {message}")

    def _export_xml_worker(self):
        try:
            out_dir = os.path.expandvars(r"%USERPROFILE%\Downloads\XMlExtracted")
            os.makedirs(out_dir, exist_ok=True)
            default_target = os.path.join(out_dir, "window_dump.xml")
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            timestamp_target = os.path.join(out_dir, f"window_dump_{timestamp}.xml")

            xml_content = None

            if self.demo_mode:
                xml_content = """<hierarchy rotation="0">
  <node class="android.widget.FrameLayout" bounds="[0,0][1080,2400]">
    <node class="android.widget.TextView" text="Nhập Mật khẩu ShopeePay" bounds="[60,300][980,420]" />
    <node class="android.widget.EditText" resource-id="com.shopee:id/payment_password_field" text="••" desc="Ô nhập mã PIN" bounds="[130,520][950,670]" focused="true" password="true" />
    <node class="android.view.View" resource-id="keyboard_number_view" bounds="[60,1100][1020,2100]" text="" desc="Bàn phím bảo mật ShopeePay" clickable="true" />
    <node class="android.widget.TextView" resource-id="key1" text="1" bounds="[180,1200][360,1360]" clickable="true" />
    <node class="android.widget.TextView" resource-id="key2" text="2" bounds="[450,1200][630,1360]" clickable="true" />
    <node class="android.widget.TextView" resource-id="key3" text="3" bounds="[720,1200][900,1360]" clickable="true" />
    <node class="android.widget.TextView" resource-id="delete_button" text="XÓA" bounds="[720,1850][900,2020]" clickable="true" />
  </node>
</hierarchy>"""
                with open(default_target, "w", encoding="utf-8") as f:
                    f.write(xml_content)
                with open(timestamp_target, "w", encoding="utf-8") as f:
                    f.write(xml_content)
            else:
                adb_bin = REAL_ADB_PATH or "adb"
                serial_args = ["-s", self.device_serial] if self.device_serial else []

                # 1. Thử dump bằng lệnh adb uiautomator dump chuẩn /sdcard/window_dump.xml
                dump_cmd = [adb_bin] + serial_args + ["shell", "uiautomator", "dump", "/sdcard/window_dump.xml"]
                subprocess.run(dump_cmd, capture_output=True, text=True, timeout=8)

                # 2. Thực hiện lệnh adb pull /sdcard/window_dump.xml %USERPROFILE%\Downloads\XMlExtracted
                pull_cmd = [adb_bin] + serial_args + ["pull", "/sdcard/window_dump.xml", default_target]
                subprocess.run(pull_cmd, capture_output=True, text=True, timeout=8)

                if os.path.isfile(default_target) and os.path.getsize(default_target) > 50:
                    with open(default_target, "r", encoding="utf-8", errors="replace") as f:
                        xml_content = f.read()
                else:
                    # Phương án dự phòng: Nếu adb dump bị vướng, trích xuất trực tiếp qua uiautomator2 (compressed=False để giữ trọn text và layout)
                    if self.device:
                        xml_content = self.device.dump_hierarchy(compressed=False)
                        with open(default_target, "w", encoding="utf-8") as f:
                            f.write(xml_content)
                        try:
                            self.device.push(default_target, "/sdcard/window_dump.xml")
                        except Exception:
                            pass
                    else:
                        self.export_finished.emit(False, "❌ Không kết nối được thiết bị để trích xuất XML!")
                        return

                if xml_content:
                    with open(timestamp_target, "w", encoding="utf-8") as f:
                        f.write(xml_content)

            size_kb = os.path.getsize(default_target) / 1024.0
            msg = f"✅ Đã xuất XML ({size_kb:.0f}KB) ra Downloads\\XMlExtracted\\window_dump.xml"
            self.export_finished.emit(True, msg)

        except Exception as e:
            self.export_finished.emit(False, f"❌ Lỗi xuất XML: {str(e)}")

    # =======================================================================
    # XỬ LÝ CHIA LƯỚI BÀN PHÍM ẢO
    # =======================================================================

    def on_grid_button_clicked(self):
        """Mở công cụ chia lưới cho phần tử đang chọn hoặc đang rê chuột."""
        target = self.hovered_element or self.click_effect_box
        if not target and self.elements:
            for e in self.elements:
                if any(k in e.get("res_id", "").lower() for k in ["keyboard", "keypad", "number", "pin"]):
                    target = e
                    break
            if not target:
                target = self.elements[0]

        if target:
            self.open_table_picker_for_element(target)
        else:
            self.lbl_status.setText("👉 Rê chuột hoặc bấm chuột phải vào khung cần chia lưới!")

    def open_table_picker_for_element(self, elem):
        """Hiển thị Popup kéo thả chia lưới phong cách Word."""
        self.table_picker_popup = WordTablePickerPopup(elem.get("label", "Khung"), self)
        pos = QCursor.pos()
        self.table_picker_popup.move(max(10, pos.x() - 60), max(10, pos.y() - 160))
        self.table_picker_popup.grid_selected.connect(lambda r, c: self._apply_grid_to_element(elem, r, c))
        self.table_picker_popup.show()

    def _apply_grid_to_element(self, elem, r, c):
        """Áp dụng cấu hình chia lưới vào phần tử."""
        if r > 0 and c > 0:
            elem["grid"] = {"rows": r, "cols": c}
            hint = " (Bàn phím số PIN)" if (r == 4 and c == 3) else ""
            self.lbl_status.setText(f"✅ Đã chia lưới {r}×{c}{hint} cho '{elem['label']}'")
            print(f"[GRID] Đã tạo lưới {r}x{c} cho phần tử '{elem['label']}'")
        else:
            elem.pop("grid", None)
            self.lbl_status.setText(f"🗑 Đã xóa lưới của '{elem['label']}'")
        self.update()

    # =======================================================================
    # TÍNH TOÁN TỈ LỆ KHUNG HÌNH (SCALING & ASPECT RATIO)
    # =======================================================================

    def calculate_scale_and_offsets(self):
        pc_w = self.width()
        pc_h = self.height()
        phone_w = self.phone_width
        phone_h = self.phone_height

        if phone_w <= 0 or phone_h <= 0 or pc_w <= 0 or pc_h <= 0:
            return 1.0, 0.0, 0.0, pc_w, pc_h

        aspect_phone = float(phone_w) / float(phone_h)
        aspect_pc = float(pc_w) / float(pc_h)

        # Ngưỡng dung sai tỷ lệ 0.8% để tránh giật viền sub-pixel (letterboxing jitter)
        # khi kích thước cửa sổ QtScrcpy chỉ lệch 1-2 pixel do làm tròn số nguyên
        if abs(aspect_pc - aspect_phone) < 0.008:
            self.video_w = float(pc_w)
            self.video_h = float(pc_h)
            self.offset_x = 0.0
            self.offset_y = 0.0
            self.scale = float(pc_w) / float(phone_w)
        elif aspect_pc > aspect_phone:
            self.video_h = float(pc_h)
            self.video_w = float(pc_h) * aspect_phone
            self.offset_x = (pc_w - self.video_w) / 2.0
            self.offset_y = 0.0
            self.scale = self.video_h / float(phone_h)
        else:
            self.video_w = float(pc_w)
            self.video_h = float(pc_w) / aspect_phone
            self.offset_x = 0.0
            self.offset_y = (pc_h - self.video_h) / 2.0
            self.scale = self.video_w / float(phone_w)

        return self.scale, self.offset_x, self.offset_y, self.video_w, self.video_h

    # =======================================================================
    # VẼ GIAO DIỆN BOUNDING BOX, Ô NHẬP LIỆU & LƯỚI BÀN PHÍM ẢO
    # =======================================================================

    def paintEvent(self, event):
        if not self.is_scanning:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        scale, off_x, off_y, vid_w, vid_h = self.calculate_scale_and_offsets()

        # Lớp nền đen mờ bao phủ video
        video_rect = QRect(int(off_x), int(off_y), int(vid_w), int(vid_h))
        painter.fillRect(video_rect, QColor(0, 0, 0, 135))

        if not self.elements:
            # Hiển thị thông báo đang trích xuất dữ liệu XML nhẹ nhàng ở giữa màn hình
            painter.setPen(QColor(0, 240, 255, 220))
            painter.setFont(QFont("Segoe UI", 11, QFont.Bold))
            painter.drawText(video_rect, Qt.AlignCenter, "🔄 Đang trích xuất dữ liệu XML...")
            painter.end()
            return

        visible_elements = self.get_filtered_elements()
        sorted_elements = sorted(visible_elements, key=lambda e: e["area"], reverse=True)
        font_label = QFont("Segoe UI", 8, QFont.Bold)
        painter.setFont(font_label)

        for elem in sorted_elements:
            box_x = int(off_x + elem["x1"] * scale)
            box_y = int(off_y + elem["y1"] * scale)
            box_w = int(elem["width"] * scale)
            box_h = int(elem["height"] * scale)
            rect = QRect(box_x, box_y, box_w, box_h)
            elem["pc_rect"] = rect

            is_hovered = (elem == self.hovered_element)
            is_input = elem.get("is_input", False)
            is_custom = elem.get("is_custom", False)
            is_just_clicked = (self.click_effect_box == elem)

            # ---------------------------------------------------------------
            # 1. THIẾT KẾ MÀU SẮC THEO YÊU CẦU:
            # - Ô NHẬP LIỆU: MÀU TÍM (PURPLE)
            # - KHUNG TỰ VẼ (#Container): MÀU VÀNG HỔ PHÁCH NEON (AMBER GOLD)
            # - CÁC KHUNG CÒN LẠI: MÀU CYAN (XANH LƠ SÁNG)
            # ---------------------------------------------------------------
            if is_just_clicked:
                pen = QPen(QColor(52, 211, 153), 3)
                painter.setPen(pen)
                painter.setBrush(QColor(52, 211, 153, 90))
            elif is_custom:
                # KHU VỰC KHUNG CONTAINER TỰ VẼ
                if is_hovered:
                    pen = QPen(QColor(253, 224, 71), 3)
                    painter.setPen(pen)
                    painter.setBrush(QColor(245, 158, 11, 75))
                else:
                    pen = QPen(QColor(245, 158, 11), 2.5)
                    painter.setPen(pen)
                    painter.setBrush(QColor(245, 158, 11, 35))
            elif is_input:
                # KHU VỰC CURSOR NHẬP LIỆU: MÀU TÍM
                if is_hovered:
                    pen = QPen(QColor(216, 180, 254), 3)
                    painter.setPen(pen)
                    painter.setBrush(QColor(168, 85, 247, 75))
                else:
                    pen = QPen(QColor(192, 38, 211), 2.5)
                    painter.setPen(pen)
                    painter.setBrush(QColor(168, 85, 247, 40))
            elif is_hovered:
                # Cyan sáng rực khi rê chuột
                pen = QPen(QColor(0, 255, 255), 3)
                painter.setPen(pen)
                painter.setBrush(QColor(0, 255, 255, 60))
            elif elem["clickable"]:
                # Khung bình thường: Cyan
                pen = QPen(QColor(0, 229, 255, 230), 2)
                painter.setPen(pen)
                painter.setBrush(QColor(0, 229, 255, 12))
            else:
                pen = QPen(QColor(0, 180, 216, 150), 1.5, Qt.DashLine)
                painter.setPen(pen)
                painter.setBrush(Qt.NoBrush)

            painter.drawRect(rect)

            # ---------------------------------------------------------------
            # 2. VẼ BIỂU TƯỢNG CURSOR ĐANG NHẤP NHÁY CHẬM TRONG Ô NHẬP LIỆU
            # ---------------------------------------------------------------
            if is_input and self.cursor_blink_visible and box_w > 15 and box_h > 10:
                cur_h = max(14, min(int(box_h * 0.65), 30))
                cur_top = box_y + (box_h - cur_h) // 2
                cur_bot = cur_top + cur_h

                metrics = painter.fontMetrics()
                text_len_px = metrics.horizontalAdvance(elem.get("text", "")) if elem.get("text") else 0
                cur_x = box_x + 14 + (text_len_px if text_len_px < box_w - 30 else 0)

                painter.fillRect(cur_x - 1, cur_top - 1, 5, cur_h + 2, QColor(192, 38, 211, 120))
                painter.fillRect(cur_x, cur_top, 3, cur_h, QColor(255, 255, 255, 255))

                painter.setPen(QPen(QColor(255, 255, 255, 240), 1.5))
                painter.drawLine(cur_x - 3, cur_top, cur_x + 5, cur_top)
                painter.drawLine(cur_x - 3, cur_bot, cur_x + 5, cur_bot)

            # ---------------------------------------------------------------
            # 3. VẼ LƯỚI BÀN PHÍM ẢO (VIRTUAL KEYPAD GRID) NẾU CÓ
            # ---------------------------------------------------------------
            if elem.get("grid"):
                g_rows = elem["grid"]["rows"]
                g_cols = elem["grid"]["cols"]

                # Font cho phím số
                key_font = QFont("Segoe UI", max(9, min(int(box_h / g_rows * 0.35), 18)), QFont.Bold)
                painter.setFont(key_font)

                for r in range(g_rows):
                    for c in range(g_cols):
                        cx1 = box_x + int(c * box_w / g_cols)
                        cy1 = box_y + int(r * box_h / g_rows)
                        cx2 = box_x + int((c + 1) * box_w / g_cols)
                        cy2 = box_y + int((r + 1) * box_h / g_rows)
                        cw = cx2 - cx1
                        ch = cy2 - cy1
                        cell_rect = QRect(cx1, cy1, cw, ch)

                        is_cell_hov = (self.hovered_grid_cell == (elem, r, c))
                        is_cell_clicked = (self.click_effect_cell == (elem, r, c))

                        if is_cell_clicked:
                            painter.setPen(QPen(QColor(52, 211, 153), 2.5))
                            painter.setBrush(QColor(52, 211, 153, 140))
                        elif is_cell_hov:
                            painter.setPen(QPen(QColor(255, 255, 255), 2))
                            painter.setBrush(QColor(0, 240, 255, 80))
                        else:
                            painter.setPen(QPen(QColor(0, 240, 255, 130), 1, Qt.DashLine))
                            painter.setBrush(QColor(15, 23, 42, 60))

                        painter.drawRect(cell_rect)

                        # Nhãn phím số (chuẩn 4x3) hoặc số thứ tự
                        if g_rows == 4 and g_cols == 3:
                            cell_text = KEYPAD_LABELS_4X3[r][c]
                        else:
                            cell_text = f"{r * g_cols + c + 1}"

                        if cell_text:
                            # Nút tròn giả lập bàn phím số
                            btn_radius = int(min(cw, ch) * 0.38)
                            btn_center = QPoint(cx1 + cw // 2, cy1 + ch // 2)
                            if not is_cell_clicked and not is_cell_hov:
                                painter.setPen(QPen(QColor(0, 240, 255, 120), 1.5))
                                painter.setBrush(QColor(20, 28, 42, 210))
                                painter.drawEllipse(btn_center, btn_radius, btn_radius)

                            if is_cell_clicked:
                                painter.setPen(QColor(255, 255, 255))
                            elif is_cell_hov:
                                painter.setPen(QColor(0, 255, 255))
                            else:
                                painter.setPen(QColor(240, 249, 255))

                            painter.drawText(cell_rect, Qt.AlignCenter, cell_text)

                painter.setFont(font_label)

            # ---------------------------------------------------------------
            # 4. VẼ NHÃN BADGE (TAG) PHÍA TRÊN MỖI PHẦN TỬ
            # ---------------------------------------------------------------
            label_text = elem["label"]
            is_custom = elem.get("is_custom", False)
            if is_custom and not label_text.startswith("🏷"):
                label_text = f"🏷 {label_text}"
            if elem.get("grid"):
                label_text = f"⊞ [{elem['grid']['rows']}×{elem['grid']['cols']}] {label_text}"
            elif is_input and not label_text.startswith("⌨"):
                label_text = f"⌨ {label_text}"

            if label_text and box_w > 20 and box_h > 12:
                if len(label_text) > 26:
                    label_text = label_text[:23] + "..."

                metrics = painter.fontMetrics()
                text_w = metrics.horizontalAdvance(label_text) + 8
                text_h = metrics.height() + 3

                tag_x = box_x + 2
                tag_y = max(box_y - text_h - 2, int(off_y) + 2) if box_y < int(off_y) + text_h else box_y + 2
                tag_rect = QRect(tag_x, tag_y, text_w, text_h)

                if is_custom:
                    painter.fillRect(tag_rect, QColor(146, 64, 14, 240))
                    painter.setPen(QPen(QColor(251, 191, 36), 1))
                    painter.drawRect(tag_rect)
                    painter.setPen(QColor(254, 243, 199))
                elif is_input:
                    painter.fillRect(tag_rect, QColor(76, 29, 149, 230))
                    painter.setPen(QPen(QColor(216, 180, 254), 1))
                    painter.drawRect(tag_rect)
                    painter.setPen(QColor(245, 243, 255))
                elif elem.get("grid"):
                    painter.fillRect(tag_rect, QColor(88, 28, 135, 240))
                    painter.setPen(QPen(QColor(0, 240, 255), 1))
                    painter.drawRect(tag_rect)
                    painter.setPen(QColor(0, 240, 255))
                else:
                    painter.fillRect(tag_rect, QColor(10, 24, 34, 230))
                    painter.setPen(QPen(QColor(0, 240, 255, 180), 1))
                    painter.drawRect(tag_rect)
                    painter.setPen(QColor(0, 240, 255))

                painter.drawText(tag_rect, Qt.AlignCenter, label_text)

        # HIỆU ỨNG THỊ GIÁC: HUY HIỆU ĐANG GHI MACRO (REC) HOẶC ĐANG PHÁT (PLAYING)
        if getattr(self, "is_recording_macro", False):
            rec_w, rec_h = 130, 26
            rec_x = int(off_x + vid_w - rec_w - 10)
            rec_y = int(off_y + 10)
            rec_rect = QRect(rec_x, rec_y, rec_w, rec_h)
            painter.setPen(QPen(QColor(239, 68, 68), 1.5))
            painter.setBrush(QColor(239, 68, 68, 180 if self.cursor_blink_visible else 80))
            painter.drawRoundedRect(rec_rect, 5, 5)
            painter.setPen(QColor(255, 255, 255))
            painter.setFont(QFont("Segoe UI", 9, QFont.Bold))
            painter.drawText(rec_rect, Qt.AlignCenter, f"● REC ({len(self.recorded_steps)})")
        elif getattr(self, "is_playing_macro", False):
            play_w, play_h = 150, 26
            play_x = int(off_x + vid_w - play_w - 10)
            play_y = int(off_y + 10)
            play_rect = QRect(play_x, play_y, play_w, play_h)
            painter.setPen(QPen(QColor(16, 185, 129), 1.5))
            painter.setBrush(QColor(16, 185, 129, 200))
            painter.drawRoundedRect(play_rect, 5, 5)
            painter.setPen(QColor(255, 255, 255))
            painter.setFont(QFont("Segoe UI", 9, QFont.Bold))
            painter.drawText(play_rect, Qt.AlignCenter, f"▶ PLAY ({self.current_playing_step}/{self.total_playing_steps})")

        # Vẽ vòng tròn hiệu ứng khi phát Macro tới tọa độ
        if getattr(self, "playback_highlight_coord", None):
            hx, hy = self.playback_highlight_coord
            pc_hx = int(off_x + hx * scale)
            pc_hy = int(off_y + hy * scale)
            painter.setPen(QPen(QColor(0, 240, 255), 3))
            painter.setBrush(QColor(0, 240, 255, 120))
            painter.drawEllipse(QPoint(pc_hx, pc_hy), 18, 18)

        # HUY HIỆU ĐANG GHI FLOW XML
        if getattr(self, "is_recording_flow", False):
            f_w, f_h = 160, 26
            f_x = int(off_x + 10)
            f_y = int(off_y + 10)
            f_rect = QRect(f_x, f_y, f_w, f_h)
            painter.setPen(QPen(QColor(239, 68, 68), 1.5))
            painter.setBrush(QColor(220, 38, 38, 190 if self.cursor_blink_visible else 100))
            painter.drawRoundedRect(f_rect, 5, 5)
            painter.setPen(QColor(255, 255, 255))
            painter.setFont(QFont("Segoe UI", 9, QFont.Bold))
            painter.drawText(f_rect, Qt.AlignCenter, f"● FLOW REC ({self.flow_screens_count} màn)")

        # VẼ KHUNG ĐANG KÉO THẢ TẠO CONTAINER MỚI
        if getattr(self, "is_drawing_container", False) and getattr(self, "is_mouse_dragging_box", False) and self.draw_start_pos and self.draw_current_pos:
            drag_rect = QRect(self.draw_start_pos, self.draw_current_pos).normalized()
            painter.setPen(QPen(QColor(251, 191, 36), 2, Qt.DashLine))
            painter.setBrush(QColor(245, 158, 11, 45))
            painter.drawRect(drag_rect)

            next_name = f"#Container{self.container_counter + 1:02d}"
            scale_val = self.scale if self.scale > 0 else 1.0
            ph_w = int(drag_rect.width() / scale_val)
            ph_h = int(drag_rect.height() / scale_val)
            info_text = f"✏️ {next_name} [{ph_w}×{ph_h} px]"

            metrics = painter.fontMetrics()
            tw = metrics.horizontalAdvance(info_text) + 12
            th = metrics.height() + 6
            bx = drag_rect.right() + 8
            by = drag_rect.bottom() + 8
            if bx + tw > self.width():
                bx = drag_rect.left() - tw - 8
            if by + th > self.height():
                by = drag_rect.top() - th - 8

            badge_rect = QRect(max(5, bx), max(5, by), tw, th)
            painter.fillRect(badge_rect, QColor(15, 23, 42, 230))
            painter.setPen(QPen(QColor(251, 191, 36), 1.5))
            painter.drawRoundedRect(badge_rect, 4, 4)
            painter.setPen(QColor(254, 243, 199))
            painter.drawText(badge_rect, Qt.AlignCenter, info_text)

        painter.end()

    # =======================================================================
    # ĐIỀU HƯỚNG CLICK CHUỘT: TÍCH HỢP CHIA LƯỚI & BẤM LIÊN TIẾP
    # =======================================================================

    def mouseMoveEvent(self, event):
        """Hover chuột qua các Bounding Box và từng ô trong lưới bàn phím ảo."""
        if not self.is_scanning:
            return

        if getattr(self, "is_drawing_container", False) and getattr(self, "is_mouse_dragging_box", False):
            self.draw_current_pos = event.pos()
            self.update()
            return

        mouse_pos = event.pos()
        old_hover = self.hovered_element
        old_cell = self.hovered_grid_cell
        self.hovered_element = None
        self.hovered_grid_cell = None

        smallest_area = float("inf")
        for elem in self.get_filtered_elements():
            pc_rect = elem.get("pc_rect")
            if pc_rect and pc_rect.contains(mouse_pos):
                if elem["area"] < smallest_area:
                    smallest_area = elem["area"]
                    self.hovered_element = elem

        if self.hovered_element and self.hovered_element.get("grid"):
            g = self.hovered_element["grid"]
            box_rect = self.hovered_element["pc_rect"]
            cols = g["cols"]
            rows = g["rows"]
            c = max(0, min(cols - 1, int((mouse_pos.x() - box_rect.x()) / (box_rect.width() / cols))))
            r = max(0, min(rows - 1, int((mouse_pos.y() - box_rect.y()) / (box_rect.height() / rows))))
            self.hovered_grid_cell = (self.hovered_element, r, c)

        if old_hover != self.hovered_element or old_cell != self.hovered_grid_cell:
            self.update()

    def mousePressEvent(self, event):
        """
        Xử lý sự kiện click chuột:
          - Đang vẽ container: Bấm chuột trái để bắt đầu kéo, chuột phải để hủy.
          - Click chuột phải: Mở Context Menu thông minh cho lập trình viên & chia lưới.
          - Click chuột trái: Bấm nút trên điện thoại hoặc ô trong lưới bàn phím ảo.
          - KHÔNG TỰ ĐỘNG TẮT OVERLAY để người dùng nhập liên tiếp mã PIN.
        """
        if not self.is_scanning:
            return

        if hasattr(self, 'bottom_container') and self.bottom_container and self.bottom_container.parent() == self:
            if self.bottom_container.geometry().contains(event.pos()):
                super().mousePressEvent(event)
                return

        # Nếu đang ở chế độ vẽ khung Container tùy chỉnh (#Container01)
        if getattr(self, "is_drawing_container", False):
            if event.button() == Qt.LeftButton:
                self.is_mouse_dragging_box = True
                self.draw_start_pos = event.pos()
                self.draw_current_pos = event.pos()
                self.update()
                return
            elif event.button() == Qt.RightButton:
                self.toggle_drawing_container()
                return

        # Bấm chuột phải: Mở Context Menu thông minh cho lập trình viên & chia lưới
        if event.button() == Qt.RightButton:
            click_pos = event.pos()
            visible_elements = self.get_filtered_elements()
            overlapping = []
            for elem in visible_elements:
                pc_rect = elem.get("pc_rect")
                if pc_rect and pc_rect.contains(click_pos):
                    overlapping.append(elem)

            # Sắp xếp các khung đè nhau từ diện tích nhỏ nhất tới lớn nhất
            overlapping.sort(key=lambda x: x["area"])

            target_elem = overlapping[0] if overlapping else self.hovered_element
            if target_elem:
                self.open_context_menu_for_element(target_elem, event.globalPos(), overlapping)
            else:
                self.open_context_menu_empty_area(event.globalPos())
            return

        if event.button() == Qt.LeftButton:
            click_pos = event.pos()
            scale, off_x, off_y, vid_w, vid_h = self.calculate_scale_and_offsets()

            target_elem = None
            smallest_area = float("inf")
            for elem in self.get_filtered_elements():
                pc_rect = elem.get("pc_rect")
                if pc_rect and pc_rect.contains(click_pos):
                    # Ưu tiên khung tự vẽ #Container nếu click trúng
                    if elem.get("is_custom"):
                        target_elem = elem
                        break
                    if elem["area"] < smallest_area:
                        smallest_area = elem["area"]
                        target_elem = elem

            if target_elem:
                if target_elem.get("grid"):
                    # Click vào một ô trong lưới bàn phím ảo
                    g = target_elem["grid"]
                    box_rect = target_elem["pc_rect"]
                    cols = g["cols"]
                    rows = g["rows"]
                    c = max(0, min(cols - 1, int((click_pos.x() - box_rect.x()) / (box_rect.width() / cols))))
                    r = max(0, min(rows - 1, int((click_pos.y() - box_rect.y()) / (box_rect.height() / rows))))

                    cell_w_phone = target_elem["width"] / cols
                    cell_h_phone = target_elem["height"] / rows
                    phone_click_x = int(target_elem["x1"] + (c + 0.5) * cell_w_phone)
                    phone_click_y = int(target_elem["y1"] + (r + 0.5) * cell_h_phone)

                    if rows == 4 and cols == 3:
                        cell_label = KEYPAD_LABELS_4X3[r][c] or f"Ô ({r+1},{c+1})"
                    else:
                        cell_label = f"Ô {r * cols + c + 1} ({r+1},{c+1})"

                    label_info = f"phím ảo '{cell_label}'"
                    self.click_effect_cell = (target_elem, r, c)
                    self.click_effect_box = None
                else:
                    phone_click_x = target_elem["center_x"]
                    phone_click_y = target_elem["center_y"]
                    label_info = f"'{target_elem['label']}'"
                    self.click_effect_box = target_elem
                    self.click_effect_cell = None
            else:
                phone_click_x = int((click_pos.x() - off_x) / scale)
                phone_click_y = int((click_pos.y() - off_y) / scale)
                phone_click_x = max(0, min(phone_click_x, self.phone_width - 1))
                phone_click_y = max(0, min(phone_click_y, self.phone_height - 1))
                label_info = f"({phone_click_x}, {phone_click_y})"
                self.click_effect_box = None
                self.click_effect_cell = None

            # Nếu đang ghi Macro -> Lưu bước click
            if getattr(self, "is_recording_macro", False):
                step_data = {
                    "type": "click",
                    "x": phone_click_x,
                    "y": phone_click_y,
                    "label": label_info,
                    "delay_ms": getattr(self, "macro_default_delay_ms", 150)
                }
                self.recorded_steps.append(step_data)
                self.lbl_status.setText(f"🔴 [Ghi Macro] Bước {len(self.recorded_steps)}: {label_info}")
                if hasattr(self, "macro_manager_dialog") and self.macro_manager_dialog:
                    self.macro_manager_dialog.on_step_recorded(step_data)

            # Báo hiệu cho XML Flow Recorder biết người dùng vừa click
            if getattr(self, "is_recording_flow", False) and self.flow_watcher_thread:
                self.flow_watcher_thread.notify_user_action()
            print(f"[CLICK] Đang gửi click: {label_info} tại ({phone_click_x}, {phone_click_y})")
            self.lbl_status.setText(f"✅ Đã bấm: {label_info}")

            self.click_effect_timer.start(180)
            self.update()

            if self.device or self.demo_mode:
                Thread(target=self._send_click_async, args=(phone_click_x, phone_click_y), daemon=True).start()

    def _send_click_async(self, x, y):
        """Thực thi click trên background thread."""
        if self.demo_mode:
            print(f"[DEMO ADB] Giả lập click thành công tại ({x}, {y})")
            return

        try:
            self.device.click(x, y)
            print(f"[ADB] Click thành công tại ({x}, {y})")
        except Exception as e:
            print(f"[ADB LỖI] Click thất bại: {str(e)}")

    def mouseReleaseEvent(self, event):
        """Nhả chuột trái khi kết thúc kéo thả vẽ khung Container (#Container01)."""
        if not self.is_scanning:
            return

        if getattr(self, "is_drawing_container", False) and getattr(self, "is_mouse_dragging_box", False):
            self.is_mouse_dragging_box = False
            end_pos = event.pos()

            x1_pc = min(self.draw_start_pos.x(), end_pos.x())
            y1_pc = min(self.draw_start_pos.y(), end_pos.y())
            x2_pc = max(self.draw_start_pos.x(), end_pos.x())
            y2_pc = max(self.draw_start_pos.y(), end_pos.y())
            w_pc = x2_pc - x1_pc
            h_pc = y2_pc - y1_pc

            scale, off_x, off_y, vid_w, vid_h = self.calculate_scale_and_offsets()

            if w_pc >= 15 and h_pc >= 15 and scale > 0:
                phone_x1 = int(round((x1_pc - off_x) / scale))
                phone_y1 = int(round((y1_pc - off_y) / scale))
                phone_x2 = int(round((x2_pc - off_x) / scale))
                phone_y2 = int(round((y2_pc - off_y) / scale))

                phone_x1 = max(0, min(self.phone_width - 1, phone_x1))
                phone_y1 = max(0, min(self.phone_height - 1, phone_y1))
                phone_x2 = max(0, min(self.phone_width, phone_x2))
                phone_y2 = max(0, min(self.phone_height, phone_y2))
                phone_w = max(1, phone_x2 - phone_x1)
                phone_h = max(1, phone_y2 - phone_y1)

                self.container_counter += 1
                container_name = f"#Container{self.container_counter:02d}"

                new_elem = {
                    "x1": phone_x1,
                    "y1": phone_y1,
                    "x2": phone_x2,
                    "y2": phone_y2,
                    "width": phone_w,
                    "height": phone_h,
                    "area": phone_w * phone_h,
                    "center_x": (phone_x1 + phone_x2) // 2,
                    "center_y": (phone_y1 + phone_y2) // 2,
                    "clickable": True,
                    "text": "",
                    "desc": f"Khung tự tạo {container_name}",
                    "res_id": container_name,
                    "short_id": container_name,
                    "label": container_name,
                    "class": "custom.user.Container",
                    "is_input": False,
                    "focused": False,
                    "password": False,
                    "is_custom": True,
                    "pc_rect": QRect(x1_pc, y1_pc, w_pc, h_pc)
                }

                self.custom_containers.append(new_elem)
                self.elements.insert(0, new_elem)
                self.hovered_element = new_elem
                self.click_effect_box = new_elem

                self.is_drawing_container = False
                self.setCursor(Qt.ArrowCursor)
                self.btn_draw.setText("✏️ Vẽ Khung")
                self.btn_draw.setObjectName("BtnDraw")
                self.btn_draw.setStyle(self.btn_draw.style())
                self.lbl_status.setText(f"✅ Đã tạo {container_name} ({phone_w}×{phone_h}px)! Đang mở bảng chia lưới...")

                self.update()
                self.open_table_picker_for_element(new_elem)
            else:
                self.lbl_status.setText("⚠️ Kích thước khung quá nhỏ! Hãy kéo thả rộng hơn.")
                self.update()

    def keyPressEvent(self, event):
        """
        Phím tắt:
          - ESC: Hủy vẽ khung hoặc Tắt chế độ Soi XML thủ công.
          - F5: Quét lại cây giao diện XML.
          - F6 / Ctrl+S: Xuất tệp XML.
          - F7: Mở cửa sổ dòng lệnh ADB nhanh.
          - F8: Bật/Tắt phát Macro.
          - F9: Bật/Tắt chế độ kéo chuột vẽ khung Container (#Container01).
          - Ctrl+K: Tự động tìm kiếm vùng bàn phím ảo.
          - 0-9 & Numpad: Bấm số tương ứng (ưu tiên lưới bàn phím 4x3 nếu có).
          - Backspace: Bấm nút Xóa trên bàn phím số.
          - Enter: Bấm nút OK / Xác nhận.
        """
        if (event.modifiers() == Qt.ControlModifier and event.key() == Qt.Key_S) or event.key() == Qt.Key_F6:
            self.export_xml_hierarchy()
            return
        elif event.key() == Qt.Key_F7:
            self.open_adb_terminal()
            return
        elif event.key() == Qt.Key_F8:
            if getattr(self, "is_recording_macro", False):
                if self.macro_manager_dialog:
                    self.macro_manager_dialog.toggle_recording()
                else:
                    self.stop_recording_macro()
            else:
                self.play_macro()
            return
        elif event.key() == Qt.Key_F9:
            self.toggle_drawing_container()
            return
        elif (event.modifiers() == Qt.ControlModifier and event.key() == Qt.Key_K):
            self.auto_detect_and_select_keyboard()
            return
        elif event.key() == Qt.Key_Escape:
            if getattr(self, "is_drawing_container", False):
                self.toggle_drawing_container()
                return
            if self.is_scanning:
                self.exit_scan_mode()
        elif event.key() == Qt.Key_F5:
            if self.is_scanning:
                self.enter_scan_mode()
        elif self.is_scanning and ((Qt.Key_0 <= event.key() <= Qt.Key_9) or (event.text().isdigit() and len(event.text()) == 1)):
            digit_char = event.text() if event.text().isdigit() else chr(event.key())

            # 1. Ưu tiên tìm trong phần tử đã chia lưới 4x3 (bàn phím ảo mô phỏng)
            for elem in self.elements:
                if elem.get("grid") and elem["grid"]["rows"] == 4 and elem["grid"]["cols"] == 3:
                    key_map = {
                        "1": (0, 0), "2": (0, 1), "3": (0, 2),
                        "4": (1, 0), "5": (1, 1), "6": (1, 2),
                        "7": (2, 0), "8": (2, 1), "9": (2, 2),
                        "0": (3, 1),
                    }
                    if digit_char in key_map:
                        r, c = key_map[digit_char]
                        cw_phone = elem["width"] / 3
                        ch_phone = elem["height"] / 4
                        px = int(elem["x1"] + (c + 0.5) * cw_phone)
                        py = int(elem["y1"] + (r + 0.5) * ch_phone)
                        self.lbl_status.setText(f"✅ Bàn phím ảo: [{digit_char}]")
                        self.click_effect_cell = (elem, r, c)
                        self.click_effect_timer.start(180)
                        self.update()
                        if getattr(self, "is_recording_macro", False):
                            step_data = {
                                "type": "click",
                                "x": px,
                                "y": py,
                                "label": f"Phím ảo [{digit_char}]",
                                "delay_ms": getattr(self, "macro_default_delay_ms", 150)
                            }
                            self.recorded_steps.append(step_data)
                            if hasattr(self, "macro_manager_dialog") and self.macro_manager_dialog:
                                self.macro_manager_dialog.on_step_recorded(step_data)
                        if self.device or self.demo_mode:
                            Thread(target=self._send_click_async, args=(px, py), daemon=True).start()
                        return

            # 2. Nếu không có lưới, tìm nút số trong các node XML thật
            for elem in self.elements:
                short_id = elem.get("short_id", "").lower()
                desc = elem.get("desc", "").strip()
                text = elem.get("text", "").strip()
                if short_id == f"key{digit_char}" or desc == digit_char or text == digit_char:
                    self.lbl_status.setText(f"✅ Phím số: [{digit_char}]")
                    self.click_effect_box = elem
                    self.click_effect_timer.start(180)
                    self.update()
                    if self.device or self.demo_mode:
                        Thread(target=self._send_click_async, args=(elem["center_x"], elem["center_y"]), daemon=True).start()
                    break
        elif self.is_scanning and event.key() == Qt.Key_Backspace:
            # 1. Ưu tiên nút Xóa trong lưới 4x3
            for elem in self.elements:
                if elem.get("grid") and elem["grid"]["rows"] == 4 and elem["grid"]["cols"] == 3:
                    r, c = 3, 2  # Phím ⌫
                    cw_phone = elem["width"] / 3
                    ch_phone = elem["height"] / 4
                    px = int(elem["x1"] + (c + 0.5) * cw_phone)
                    py = int(elem["y1"] + (r + 0.5) * ch_phone)
                    self.lbl_status.setText("✅ Bàn phím ảo: [⌫ Xóa]")
                    self.click_effect_cell = (elem, r, c)
                    self.click_effect_timer.start(180)
                    self.update()
                    if self.device or self.demo_mode:
                        Thread(target=self._send_click_async, args=(px, py), daemon=True).start()
                    return

            # 2. Tìm nút Xóa trong XML thật
            for elem in self.elements:
                short_id = elem.get("short_id", "").lower()
                desc = elem.get("desc", "").lower()
                if any(k in short_id or k in desc for k in ["delete", "del", "xóa", "backspace"]):
                    self.lbl_status.setText(f"✅ Đã bấm: {elem['label']}")
                    self.click_effect_box = elem
                    self.click_effect_timer.start(180)
                    self.update()
                    if self.device or self.demo_mode:
                        Thread(target=self._send_click_async, args=(elem["center_x"], elem["center_y"]), daemon=True).start()
                    break
        elif self.is_scanning and event.key() in (Qt.Key_Return, Qt.Key_Enter):
            for elem in self.elements:
                short_id = elem.get("short_id", "").lower()
                desc = elem.get("desc", "").lower()
                text = elem.get("text", "").lower()
                if any(k in short_id or k in desc or k in text for k in ["enter", "ok", "xác nhận", "confirm"]):
                    self.lbl_status.setText(f"✅ Đã bấm: {elem['label']}")
                    self.click_effect_box = elem
                    self.click_effect_timer.start(180)
                    self.update()
                    if self.device or self.demo_mode:
                        Thread(target=self._send_click_async, args=(elem["center_x"], elem["center_y"]), daemon=True).start()
                    break
        else:
            super().keyPressEvent(event)


# ===========================================================================
# CỬA SỔ GIẢ LẬP QTSCRCPY (CHO PHÉP TEST NHẬP PIN & CHIA LƯỚI DEMO)
# ===========================================================================

class MockQtScrcpyWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Phone-R3CT104B80P")
        self.resize(380, 800)
        self.setStyleSheet("""
            QWidget {
                background-color: #0B0F19;
                color: #FFFFFF;
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 30, 25, 30)
        layout.setAlignment(Qt.AlignCenter)

        title = QLabel("📱 MÔ PHỎNG PHONE-R3CT104B80P", self)
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 15px; font-weight: bold; color: #38BDF8; margin-bottom: 12px;")
        layout.addWidget(title)

        desc = QLabel(
            "🔒 Màn hình ShopeePay / Bàn phím bảo mật.\n\n"
            "👉 Bấm [🔍 Soi XML] để hiển thị khung.\n"
            "👉 Chuột phải vào ô 'Bàn phím bảo mật ShopeePay' để chia lưới 4×3 kéo thả như Word!\n"
            "👉 Bấm liên tiếp các số để nhập PIN.\n"
            "👉 Bấm [⏻ Thoát ứng dụng] ngay bên dưới để đóng hoàn toàn.",
            self
        )
        desc.setWordWrap(True)
        desc.setAlignment(Qt.AlignCenter)
        desc.setStyleSheet("font-size: 12px; color: #94A3B8; line-height: 1.6;")
        layout.addWidget(desc)


# ===========================================================================
# ĐIỂM KHỞI CHẠY CHƯƠNG TRÌNH (MAIN ENTRY POINT)
# ===========================================================================

def main():
    import argparse
    parser = argparse.ArgumentParser(description="QtScrcpy Transparent Overlay Bypass FLAG_SECURE")
    parser.add_argument("--title", default="QtScrcpy", help="Từ khóa tiêu đề hoặc thiết bị (Mặc định: QtScrcpy)")
    parser.add_argument("--serial", default=None, help="Serial thiết bị ADB (Mặc định: tự động quét)")
    parser.add_argument("--demo", action="store_true", help="Chạy chế độ thử nghiệm (mô phỏng nhập mã PIN)")
    args = parser.parse_args()

    print("==================================================================")
    print(" 🚀 KHỞI ĐỘNG OVERLAY TRỢ LÝ QTSCRCPY (FLAG_SECURE BYPASS) ")
    print("==================================================================")
    print(f" * Backend GUI: {QT_BACKEND}")
    print(f" * Windows API: {'win32gui' if HAVE_WIN32GUI else 'ctypes native'}")
    print(f" * Đường dẫn ADB: {REAL_ADB_PATH or 'Mặc định trên PATH'}")
    print(f" * Thiết bị ADB: {args.serial or 'Tự động quét thiết bị kết nối'}")
    print(f" * Chế độ Demo: {'BẬT (Mô phỏng nhập PIN 6 số)' if args.demo else 'TẮT (Chế độ thật qua ADB)'}")
    print(" * Mẹo: Bấm chuột phải vào bất kỳ khung nào để chia lưới bàn phím!")
    print("==================================================================")
    app = QApplication(sys.argv)
    # RẤT QUAN TRỌNG: Không đóng ứng dụng khi đóng các cửa sổ con (như ADB, Cài đặt, Macro)
    # vì Overlay màn hình chính đang ở chế độ ẩn để không che khuất điện thoại
    app.setQuitOnLastWindowClosed(False)

    mock_win = None
    if args.demo:
        mock_win = MockQtScrcpyWindow()
        mock_win.show()

    overlay = TransparentOverlay(target_title=args.title, device_serial=args.serial, demo_mode=args.demo)
    overlay.show()

    sys.exit(app.exec_() if hasattr(app, "exec_") else app.exec())


if __name__ == "__main__":
    main()
