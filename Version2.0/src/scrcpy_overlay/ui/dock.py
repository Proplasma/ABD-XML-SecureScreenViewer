"""External 2-tier Control Dock positioned outside the QtScrcpy window."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..core.models import FilterMode


class ExternalControlDock(QWidget):
    """Floating control dock anchored below/above or to the left of the phone window."""

    scan_requested = Signal()
    close_scan_requested = Signal()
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
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._last_device_text = ""
        self._is_scanning = False
        self._is_pinned = False
        self._dock_position = "bottom_top"  # "bottom_top" | "left"
        self._last_geo: tuple[int, int, int, int] | None = None
        self._last_target_geo: tuple[int, int, int, int] | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self.frame = QFrame()
        self.frame.setObjectName("DockFrame")
        self.frame.setStyleSheet(
            """
            QFrame#DockFrame {
                background-color: rgba(15, 23, 42, 240);
                border: 1.5px solid #00e5ff;
                border-radius: 8px;
            }
            QPushButton {
                background-color: #1e293b; color: #e2e8f0;
                border: 1px solid #334155; border-radius: 4px;
                padding: 4px 8px; font-size: 11px; font-weight: bold;
            }
            QPushButton:hover { background-color: #334155; border-color: #00e5ff; }
            QPushButton#BtnScan { background-color: #0369a1; border-color: #38bdf8; color: #ffffff; }
            QPushButton#BtnClose { background-color: #7f1d1d; border-color: #ef4444; color: #fecaca; }
            QPushButton#BtnAdb { background-color: #052e16; border-color: #22c55e; color: #4ade80; font-family: Consolas; }
            QPushButton#BtnDraw { background-color: #451a03; border-color: #f59e0b; color: #fcd34d; }
            QPushButton#BtnDrawActive { background-color: #b45309; border-color: #fde68a; color: #ffffff; }
            QPushButton#BtnPinActive { background-color: #065f46; border-color: #34d399; color: #ecfdf5; }
            QPushButton#BtnQuit { background-color: #991b1b; border-color: #f87171; color: #ffffff; }
            QCheckBox { color: #cbd5e1; font-size: 11px; spacing: 4px; }
            QLabel { color: #94a3b8; font-size: 11px; }
            """
        )
        outer.addWidget(self.frame)

        root_layout = QVBoxLayout(self.frame)
        root_layout.setContentsMargins(8, 6, 8, 6)
        root_layout.setSpacing(5)

        # Tier 1: Primary Actions in a flexible GridLayout
        self.actions_grid = QGridLayout()
        self.actions_grid.setSpacing(4)

        self.btn_scan = QPushButton("🔍 Soi XML (F5)")
        self.btn_scan.setObjectName("BtnScan")
        self.btn_scan.clicked.connect(self.scan_requested.emit)

        self.btn_close_scan = QPushButton("❌ Tắt (ESC)")
        self.btn_close_scan.setObjectName("BtnClose")
        self.btn_close_scan.clicked.connect(self.close_scan_requested.emit)
        self.btn_close_scan.setVisible(False)

        self.btn_adb = QPushButton("💻 Lệnh ADB")
        self.btn_adb.setObjectName("BtnAdb")
        self.btn_adb.clicked.connect(self.adb_terminal_requested.emit)

        self.btn_macro = QPushButton("🎬 Macro")
        self.btn_macro.clicked.connect(self.macro_requested.emit)

        self.btn_flow = QPushButton("🔴 Flow XML")
        self.btn_flow.clicked.connect(self.flow_toggle_requested.emit)

        self.btn_settings = QPushButton("⚙️")
        self.btn_settings.setToolTip("Cài đặt XML Flow Recorder")
        self.btn_settings.clicked.connect(self.settings_requested.emit)

        self.btn_export = QPushButton("📥 Xuất XML")
        self.btn_export.clicked.connect(self.export_xml_requested.emit)

        self.btn_draw = QPushButton("✏️ Vẽ Khung (F9)")
        self.btn_draw.setObjectName("BtnDraw")
        self.btn_draw.clicked.connect(self.draw_container_requested.emit)

        self.btn_auto_kbd = QPushButton("📐 Bàn phím (Ctrl+K)")
        self.btn_auto_kbd.clicked.connect(self.auto_keyboard_requested.emit)

        self.btn_pin = QPushButton("📌 Ghim")
        self.btn_pin.setToolTip("Ghim cứng khóa cửa sổ tool vào màn hình điện thoại hiện tại")
        self.btn_pin.clicked.connect(self._toggle_pin)

        self.btn_dock_pos = QPushButton("◧ Trái")
        self.btn_dock_pos.setToolTip("Chuyển vị trí Dock sang bên trái hoặc trên/dưới màn hình")
        self.btn_dock_pos.clicked.connect(self.toggle_dock_position)

        self._action_buttons = [
            self.btn_scan,
            self.btn_close_scan,
            self.btn_adb,
            self.btn_macro,
            self.btn_flow,
            self.btn_settings,
            self.btn_export,
            self.btn_draw,
            self.btn_auto_kbd,
            self.btn_pin,
            self.btn_dock_pos,
        ]
        root_layout.addLayout(self.actions_grid)

        # Tier 2A: Filter bar (visible when scanning)
        self.filter_bar = QWidget()
        self.filter_grid = QGridLayout(self.filter_bar)
        self.filter_grid.setContentsMargins(0, 0, 0, 0)
        self.filter_grid.setSpacing(6)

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

        # Tier 2B: Status & Quit bar
        self.status_bar = QWidget()
        s_layout = QHBoxLayout(self.status_bar)
        s_layout.setContentsMargins(0, 0, 0, 0)
        s_layout.setSpacing(8)

        self.lbl_device = QLabel("● Chưa kết nối")
        self.lbl_device.setStyleSheet("color: #38bdf8; font-weight: bold;")
        self.lbl_status = QLabel("Sẵn sàng")
        self.btn_quit = QPushButton("⏻ Thoát")
        self.btn_quit.setObjectName("BtnQuit")
        self.btn_quit.clicked.connect(self.quit_requested.emit)

        s_layout.addWidget(self.lbl_device)
        s_layout.addWidget(self.lbl_status, 1)
        s_layout.addWidget(self.btn_quit)
        root_layout.addWidget(self.status_bar)

        self._apply_dock_layout()

    def _toggle_pin(self) -> None:
        self.set_pinned_state(not self._is_pinned)
        self.pin_toggled.emit(self._is_pinned)

    def set_pinned_state(self, pinned: bool) -> None:
        self._is_pinned = pinned
        self.btn_pin.setText("🔒 Đã ghim" if pinned else "📌 Ghim")
        self.btn_pin.setObjectName("BtnPinActive" if pinned else "")
        self.btn_pin.style().unpolish(self.btn_pin)
        self.btn_pin.style().polish(self.btn_pin)

    def toggle_dock_position(self) -> None:
        self._dock_position = "left" if self._dock_position == "bottom_top" else "bottom_top"
        self.btn_dock_pos.setText("⬓ Trên/Dưới" if self._dock_position == "left" else "◧ Trái")
        self._last_geo = None
        self._apply_dock_layout()
        if self._last_target_geo is not None:
            self.sync_position(*self._last_target_geo)

    def _apply_dock_layout(self) -> None:
        for grid in (self.actions_grid, self.filter_grid):
            while grid.count():
                grid.takeAt(0)

        if self._dock_position == "left":
            for idx, btn in enumerate(self._action_buttons):
                self.actions_grid.addWidget(btn, idx // 2, idx % 2)
            for idx, (chk, _mode) in enumerate(self._filter_checks):
                self.filter_grid.addWidget(chk, idx // 2, idx % 2)
            self.filter_grid.addWidget(self.lbl_count, 2, 1)

            self.setFixedWidth(250)
            self.setFixedHeight(340 if self._is_scanning else 260)
        else:
            for idx, btn in enumerate(self._action_buttons):
                self.actions_grid.addWidget(btn, 0, idx)
            for idx, (chk, _mode) in enumerate(self._filter_checks):
                self.filter_grid.addWidget(chk, 0, idx)
            self.filter_grid.addWidget(self.lbl_count, 0, len(self._filter_checks))

            self.setMinimumWidth(820)
            self.setMaximumWidth(16777215)
            self.setFixedHeight(96 if self._is_scanning else 76)

    def _select_filter(self, mode: FilterMode) -> None:
        for chk, m in self._filter_checks:
            chk.setChecked(m == mode)
        self.filter_changed.emit(mode)

    def set_scan_state(self, scanning: bool) -> None:
        self._is_scanning = scanning
        self.btn_scan.setText("🔄 Quét lại (F5)" if scanning else "🔍 Soi XML (F5)")
        self.btn_close_scan.setVisible(scanning)
        self.filter_bar.setVisible(scanning)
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
        """Anchor dock below/above or to the left of the phone window without adjustSize()."""
        self._last_target_geo = (target_x, target_y, target_w, target_h)
        screen = QApplication.primaryScreen()
        avail = screen.availableGeometry() if screen else None

        if self._dock_position == "left":
            dock_w = 250
            dock_h = self.height()
            dock_x = target_x - dock_w - 6
            dock_y = target_y
            if avail is not None:
                if dock_x < avail.left():
                    dock_x = avail.left()
                dock_y = max(avail.top(), min(dock_y, avail.bottom() - dock_h))
        else:
            dock_w = max(820, target_w)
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
