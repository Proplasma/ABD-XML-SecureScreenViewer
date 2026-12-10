"""External Control Dock positioned cleanly on the left (default) or below/above QtScrcpy."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..core.models import FilterMode


class ExternalControlDock(QWidget):
    """Floating control dock anchored on the left (1-column) or below/above the phone window."""

    scan_requested = Signal()
    close_scan_requested = Signal()
    copy_text_requested = Signal()
    adb_terminal_requested = Signal()
    macro_requested = Signal()
    flow_toggle_requested = Signal()
    settings_requested = Signal()
    export_xml_requested = Signal()
    draw_container_requested = Signal()
    auto_keyboard_requested = Signal()
    pin_toggled = Signal(bool)
    filter_changed = Signal(object)  # FilterMode
    quit_requested = Signal()

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool,
        )
        # Keep Dock opaque (no WA_TranslucentBackground) to avoid Windows GDI layered-window
        # crashes when resizing or toggling child widgets like QCheckBox / Log Drawer.
        self._last_device_text = ""
        self._is_scanning = False
        self._is_pinned = False
        self._log_expanded = False
        self._dock_position = "left"  # Default: 1-column sidebar on the left
        self._last_geo: tuple[int, int, int, int] | None = None
        self._last_target_geo: tuple[int, int, int, int] | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self.frame = QFrame()
        self.frame.setObjectName("DockFrame")
        self.frame.setStyleSheet(
            """
            QFrame#DockFrame {
                background-color: #0f172a;
                border: 1.5px solid #00e5ff;
            }
            QPushButton {
                background-color: #1e293b; color: #e2e8f0;
                border: 1px solid #334155; border-radius: 5px;
                padding: 5px 8px; font-size: 11px; font-weight: 600;
                text-align: left;
            }
            QPushButton:hover { background-color: #334155; border-color: #38bdf8; }
            QPushButton#BtnScan { background-color: #0369a1; border-color: #38bdf8; color: #ffffff; }
            QPushButton#BtnScan:hover { background-color: #0284c7; }
            QPushButton#BtnClose { background-color: #7f1d1d; border-color: #ef4444; color: #fecaca; }
            QPushButton#BtnCopyActive { background-color: #0e7490; border-color: #22d3ee; color: #ffffff; }
            QPushButton#BtnAdb { background-color: #052e16; border-color: #22c55e; color: #4ade80; font-family: Consolas; }
            QPushButton#BtnDraw { background-color: #451a03; border-color: #f59e0b; color: #fcd34d; }
            QPushButton#BtnDrawActive { background-color: #b45309; border-color: #fde68a; color: #ffffff; }
            QPushButton#BtnPinActive { background-color: #065f46; border-color: #34d399; color: #ecfdf5; }
            QPushButton#BtnQuit {
                background-color: #991b1b; border-color: #f87171; color: #ffffff;
                text-align: center; padding: 4px 6px;
            }
            QPushButton#BtnQuit:hover { background-color: #b91c1c; }
            QCheckBox { color: #cbd5e1; font-size: 11px; spacing: 5px; }
            QLabel { color: #94a3b8; font-size: 10.5px; }
            """
        )
        outer.addWidget(self.frame)

        root_layout = QVBoxLayout(self.frame)
        root_layout.setContentsMargins(7, 7, 7, 7)
        root_layout.setSpacing(5)

        # Header / Device indicator
        self.lbl_device = QLabel("● Chưa kết nối")
        self.lbl_device.setStyleSheet("color: #38bdf8; font-size: 11px; font-weight: bold;")
        root_layout.addWidget(self.lbl_device)

        # Primary Actions in a flexible GridLayout (1 column in left mode, 1 row in bottom_top)
        self.actions_grid = QGridLayout()
        self.actions_grid.setSpacing(4)

        self.btn_scan = QPushButton("🔍 Soi XML (F5)")
        self.btn_scan.setObjectName("BtnScan")
        self.btn_scan.clicked.connect(self.scan_requested.emit)

        self.btn_close_scan = QPushButton("❌ Tắt XML (ESC)")
        self.btn_close_scan.setObjectName("BtnClose")
        self.btn_close_scan.clicked.connect(self.close_scan_requested.emit)
        self.btn_close_scan.setVisible(False)

        self.btn_copy_text = QPushButton("📋 Copy Text")
        self.btn_copy_text.setToolTip("Bật chế độ click vào chữ để copy nhanh (hoặc rê chuột + Ctrl+C)")
        self.btn_copy_text.clicked.connect(self.copy_text_requested.emit)

        self.btn_draw = QPushButton("✏️ Vẽ Khung (F9)")
        self.btn_draw.setObjectName("BtnDraw")
        self.btn_draw.clicked.connect(self.draw_container_requested.emit)

        self.btn_auto_kbd = QPushButton("📐 Bàn phím (^K)")
        self.btn_auto_kbd.setToolTip("Tự động nhận diện vùng bàn phím (Ctrl+K)")
        self.btn_auto_kbd.clicked.connect(self.auto_keyboard_requested.emit)

        self.btn_adb = QPushButton("💻 Lệnh ADB")
        self.btn_adb.setObjectName("BtnAdb")
        self.btn_adb.clicked.connect(self.adb_terminal_requested.emit)

        self.btn_macro = QPushButton("🎬 Macro (F8)")
        self.btn_macro.clicked.connect(self.macro_requested.emit)

        self.btn_flow = QPushButton("🔴 Flow XML")
        self.btn_flow.clicked.connect(self.flow_toggle_requested.emit)

        self.btn_export = QPushButton("📥 Xuất XML")
        self.btn_export.clicked.connect(self.export_xml_requested.emit)

        self.btn_settings = QPushButton("⚙️ Cài đặt")
        self.btn_settings.setToolTip("Cài đặt XML Flow Recorder")
        self.btn_settings.clicked.connect(self.settings_requested.emit)

        self.btn_pin = QPushButton("📌 Ghim cửa sổ")
        self.btn_pin.setToolTip("Ghim cứng khóa cửa sổ tool vào màn hình điện thoại hiện tại")
        self.btn_pin.clicked.connect(self._toggle_pin)

        self.btn_dock_pos = QPushButton("⬓ Trên/Dưới")
        self.btn_dock_pos.setToolTip("Chuyển vị trí Dock sang Trên/Dưới hoặc Bên trái")
        self.btn_dock_pos.clicked.connect(self.toggle_dock_position)

        self._action_buttons = [
            self.btn_scan,
            self.btn_close_scan,
            self.btn_copy_text,
            self.btn_draw,
            self.btn_auto_kbd,
            self.btn_adb,
            self.btn_macro,
            self.btn_flow,
            self.btn_export,
            self.btn_settings,
            self.btn_pin,
            self.btn_dock_pos,
        ]
        root_layout.addLayout(self.actions_grid)

        # Filter bar (visible when scanning)
        self.filter_bar = QWidget()
        self.filter_grid = QGridLayout(self.filter_bar)
        self.filter_grid.setContentsMargins(2, 4, 2, 2)
        self.filter_grid.setSpacing(4)

        self.chk_clickable = QCheckBox("Nút bấm")
        self.chk_input = QCheckBox("Ô nhập")
        self.chk_text = QCheckBox("Có chữ")
        self.chk_keyboard = QCheckBox("⌨ Bàn phím")
        self.chk_all = QCheckBox("Tất cả")
        self.chk_all.setChecked(True)

        self._filter_checks = [
            (self.chk_all, FilterMode.ALL),
            (self.chk_clickable, FilterMode.CLICKABLE),
            (self.chk_input, FilterMode.INPUT),
            (self.chk_text, FilterMode.HAS_TEXT),
            (self.chk_keyboard, FilterMode.KEYBOARD),
        ]
        for chk, mode in self._filter_checks:
            chk.clicked.connect(lambda _=False, m=mode: self._select_filter(m))

        self.lbl_count = QLabel("(0/0)")
        self.filter_bar.setVisible(False)
        root_layout.addWidget(self.filter_bar)

        # Status & Quit footer
        self.status_bar = QWidget()
        self.status_layout = QVBoxLayout(self.status_bar)
        self.status_layout.setContentsMargins(0, 2, 0, 0)
        self.status_layout.setSpacing(4)

        self.lbl_status = QLabel("Sẵn sàng")
        self.lbl_status.setWordWrap(True)
        self.btn_quit = QPushButton("⏻ Thoát")
        self.btn_quit.setObjectName("BtnQuit")
        self.btn_quit.clicked.connect(self.quit_requested.emit)

        self.status_layout.addWidget(self.lbl_status)

        # Dropdown Log Toggle + Expandable Log Box
        self.btn_log_toggle = QPushButton("📜 Log thao tác ▾")
        self.btn_log_toggle.setToolTip("Mở/đóng khung xem log thao tác & CMD trực tiếp")
        self.btn_log_toggle.clicked.connect(self.toggle_log_drawer)
        self.status_layout.addWidget(self.btn_log_toggle)

        self.log_drawer = QPlainTextEdit()
        self.log_drawer.setReadOnly(True)
        self.log_drawer.setMaximumBlockCount(300)
        self.log_drawer.setFont(QFont("Consolas", 8))
        self.log_drawer.setFixedHeight(130)
        self.log_drawer.setStyleSheet(
            "background-color: #020617; color: #38bdf8; border: 1px solid #1e293b; border-radius: 4px; padding: 3px;"
        )
        self.log_drawer.setVisible(False)
        self.status_layout.addWidget(self.log_drawer)

        self.status_layout.addWidget(self.btn_quit)
        root_layout.addWidget(self.status_bar)

        self._apply_dock_layout()

    def toggle_log_drawer(self) -> None:
        self._log_expanded = not self._log_expanded
        self.btn_log_toggle.setText("📜 Log thao tác ▴" if self._log_expanded else "📜 Log thao tác ▾")
        self.log_drawer.setVisible(self._log_expanded)
        self._apply_dock_layout()
        if self._last_target_geo is not None:
            self._last_geo = None
            self.sync_position(*self._last_target_geo)

    def append_log(self, line: str) -> None:
        self.log_drawer.appendPlainText(line)

    def _toggle_pin(self) -> None:
        self.set_pinned_state(not self._is_pinned)
        self.pin_toggled.emit(self._is_pinned)

    def set_pinned_state(self, pinned: bool) -> None:
        self._is_pinned = pinned
        self.btn_pin.setText("🔒 Đã ghim" if pinned else "📌 Ghim cửa sổ")
        self.btn_pin.setObjectName("BtnPinActive" if pinned else "")
        self.btn_pin.style().unpolish(self.btn_pin)
        self.btn_pin.style().polish(self.btn_pin)

    def set_copy_text_state(self, active: bool) -> None:
        self.btn_copy_text.setText("❌ Hủy Copy" if active else "📋 Copy Text")
        self.btn_copy_text.setObjectName("BtnCopyActive" if active else "")
        self.btn_copy_text.style().unpolish(self.btn_copy_text)
        self.btn_copy_text.style().polish(self.btn_copy_text)

    def toggle_dock_position(self) -> None:
        self._dock_position = "bottom_top" if self._dock_position == "left" else "left"
        self.btn_dock_pos.setText("⬓ Trên/Dưới" if self._dock_position == "left" else "◧ Bên trái")
        self._last_geo = None
        self._apply_dock_layout()
        if self._last_target_geo is not None:
            self.sync_position(*self._last_target_geo)

    def _apply_dock_layout(self) -> None:
        for grid in (self.actions_grid, self.filter_grid):
            while grid.count():
                grid.takeAt(0)

        extra_log_h = 136 if self._log_expanded else 0
        if self._dock_position == "left":
            # Single-column sleek vertical sidebar
            for idx, btn in enumerate(self._action_buttons):
                self.actions_grid.addWidget(btn, idx, 0)
            for idx, (chk, _mode) in enumerate(self._filter_checks):
                self.filter_grid.addWidget(chk, idx // 2, idx % 2)
            self.filter_grid.addWidget(self.lbl_count, 2, 1)

            self.setFixedWidth(164 if not self._log_expanded else 260)
            base_h = 496 if self._is_scanning else 418
            self.setFixedHeight(base_h + extra_log_h)
        else:
            # Compact 2-row horizontal bar for bottom/top mode
            cols = 6
            for idx, btn in enumerate(self._action_buttons):
                self.actions_grid.addWidget(btn, idx // cols, idx % cols)
            for idx, (chk, _mode) in enumerate(self._filter_checks):
                self.filter_grid.addWidget(chk, 0, idx)
            self.filter_grid.addWidget(self.lbl_count, 0, len(self._filter_checks))

            self.setMinimumWidth(680)
            self.setMaximumWidth(16777215)
            base_h = 176 if self._is_scanning else 150
            self.setFixedHeight(base_h + extra_log_h)

    def _select_filter(self, mode: FilterMode) -> None:
        for chk, m in self._filter_checks:
            chk.blockSignals(True)
            chk.setChecked(m == mode)
            chk.blockSignals(False)
        self.filter_changed.emit(mode)

    def set_scan_state(self, scanning: bool) -> None:
        changed = self._is_scanning != scanning
        self._is_scanning = scanning
        self.btn_scan.setText("🔄 Quét lại (F5)" if scanning else "🔍 Soi XML (F5)")
        self.btn_close_scan.setVisible(scanning)
        self.filter_bar.setVisible(scanning)
        if changed:
            self._apply_dock_layout()
        if self._last_target_geo is not None:
            self._last_geo = None
            self.sync_position(*self._last_target_geo)

    def set_drawing_state(self, drawing: bool) -> None:
        self.btn_draw.setText("❌ Hủy vẽ (ESC)" if drawing else "✏️ Vẽ Khung (F9)")
        self.btn_draw.setObjectName("BtnDrawActive" if drawing else "BtnDraw")
        self.btn_draw.style().unpolish(self.btn_draw)
        self.btn_draw.style().polish(self.btn_draw)

    def set_flow_state(self, recording: bool, count: int = 0) -> None:
        self.btn_flow.setText(f"⏹ Dừng ({count})" if recording else "🔴 Flow XML")

    def set_device_name(self, name: str) -> None:
        text = f"● {name}" if name else "● Chưa kết nối"
        if text != self._last_device_text:
            self._last_device_text = text
            self.lbl_device.setText(text)

    def set_status_text(self, text: str) -> None:
        self.lbl_status.setText(text)

    def set_element_counts(self, visible: int, total: int) -> None:
        self.lbl_count.setText(f"({visible}/{total})")

    def sync_position(self, target_x: int, target_y: int, target_w: int, target_h: int) -> None:
        """Anchor dock on the left (default) or below/above the phone window without adjustSize()."""
        self._last_target_geo = (target_x, target_y, target_w, target_h)
        screen = QApplication.primaryScreen()
        avail = screen.availableGeometry() if screen else None

        if self._dock_position == "left":
            dock_w = self.width()
            dock_h = self.height()
            dock_x = target_x - dock_w - 6
            dock_y = target_y
            if avail is not None:
                if dock_x < avail.left():
                    dock_x = avail.left()
                dock_y = max(avail.top(), min(dock_y, avail.bottom() - dock_h))
        else:
            dock_w = max(680, target_w)
            dock_h = self.height()
            dock_x = target_x + (target_w - dock_w) // 2
            dock_y = target_y + target_h + 6
            if avail is not None and dock_y + dock_h > avail.bottom():
                above_y = target_y - dock_h - 6
                dock_y = above_y if above_y >= avail.top() else (avail.bottom() - dock_h)

        new_geo = (dock_x, dock_y, dock_w, dock_h)
        if new_geo != self._last_geo:
            self._last_geo = new_geo
            self.setGeometry(*new_geo)
