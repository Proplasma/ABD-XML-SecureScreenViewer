"""Transparent interactive overlay bound to QtScrcpy / Mock window."""

from __future__ import annotations

import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger("scrcpy_overlay")
logger.setLevel(logging.INFO)

from PySide6.QtCore import QObject, QPoint, QRect, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QBrush, QColor, QFont, QKeyEvent, QMouseEvent, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
)

from ..core.adb import discover_adb_binary, dump_xml_in_memory, list_connected_serials
from ..core.config import get_default_xml_export_dir, load_recorder_settings
from ..core.coordinates import (
    compute_grid_cells,
    default_4x3_key_map,
    device_to_overlay,
    overlay_to_device,
)
from ..core.models import (
    Bounds,
    CustomContainer,
    FilterMode,
    GridConfig,
    MacroProfile,
    UiNode,
)
from ..core.window_tracker import WindowGeometry, find_target_windows, get_window_geometry
from ..core.xml_parser import (
    detect_keyboard_candidates,
    filter_nodes,
    generate_u2_selector,
    generate_xpath,
)
from .adb_terminal import AdbCommandDialog
from .dock import ExternalControlDock
from .grid_picker import WordTablePickerPopup
from .macro_dialog import MacroManagerDialog, MacroPlaybackWorker
from .recorder_dialog import XmlFlowWatcherThread, XmlRecorderSettingsDialog
from .workers import DEMO_XML, KeyWorker, TapWorker, XMLScannerWorker

try:
    import uiautomator2 as u2
except ImportError:
    u2 = None  # type: ignore[assignment]


class _QtLogEmitter(QObject):
    """QObject signal emitter for thread-safe log forwarding to Dock."""

    log_emitted = Signal(str)


class _QtLogHandler(logging.Handler):
    """Plain logging.Handler using composition (avoids QObject multiple-inheritance)."""

    def __init__(self, emitter: _QtLogEmitter) -> None:
        super().__init__()
        self._emitter = emitter
        self.setFormatter(logging.Formatter("[%(asctime)s] %(message)s", datefmt="%H:%M:%S"))

    def emit(self, record: logging.LogRecord) -> None:
        try:
            self._emitter.log_emitted.emit(self.format(record))
        except Exception:
            pass


class TransparentOverlay(QWidget):
    """Frameless transparent overlay synchronized to the target phone window."""

    def __init__(
        self,
        data_dir: Path,
        demo: bool = False,
        mock_window: Optional[QWidget] = None,
    ) -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMouseTracking(True)

        self.data_dir = data_dir
        self.demo = demo
        self.mock_window = mock_window
        self.adb_path = discover_adb_binary() or "adb"
        self.serial: Optional[str] = "DEMO_DEVICE" if demo else None
        self.device_client: Any = None

        self.phone_w = 1080
        self.phone_h = 2400
        self.nodes: list[UiNode] = []
        self.visible_nodes: list[UiNode] = []
        self.custom_containers: list[CustomContainer] = []
        self.container_counter = 0
        self.last_raw_xml: str = ""
        self.filter_mode = FilterMode.ALL

        self.is_scanning = False
        self.is_pinned = False
        self.is_copy_text_mode = False
        self.is_drawing_container = False
        self.draw_start: Optional[QPoint] = None
        self.draw_current: Optional[QPoint] = None

        self.hovered_node: Optional[UiNode] = None
        self.click_flash_node: Optional[UiNode] = None
        self.ibeam_visible = True
        self._last_geo: tuple[int, int, int, int] | None = None
        self._target_hwnd: int = int(mock_window.winId()) if mock_window else 0
        self._workers: list[Any] = []

        # Dialogs & Dock
        self.dock = ExternalControlDock()
        self._log_emitter = _QtLogEmitter(self)
        self._log_handler = _QtLogHandler(self._log_emitter)
        self._log_emitter.log_emitted.connect(self.dock.append_log)
        logger.addHandler(self._log_handler)
        self.adb_dialog: Optional[AdbCommandDialog] = None
        self.macro_dialog: Optional[MacroManagerDialog] = None
        self.macro_worker: Optional[MacroPlaybackWorker] = None
        self.flow_thread: Optional[XmlFlowWatcherThread] = None
        self.recorder_settings = load_recorder_settings(data_dir)

        self._connect_dock()
        self._init_device_connection()

        # Timers: geometry tracking (50ms with change guard) & blinking I-beam (700ms)
        self.track_timer = QTimer(self)
        self.track_timer.timeout.connect(self._track_target_window)
        self.track_timer.start(50)

        self.blink_timer = QTimer(self)
        self.blink_timer.timeout.connect(self._toggle_ibeam)
        self.blink_timer.start(700)

        self.dock.show()
        self._track_target_window()

    def _connect_dock(self) -> None:
        self.dock.scan_requested.connect(self.start_xml_scan)
        self.dock.close_scan_requested.connect(self.exit_scan_mode)
        self.dock.copy_text_requested.connect(self.toggle_copy_text_mode)
        self.dock.adb_terminal_requested.connect(self.open_adb_terminal)
        self.dock.macro_requested.connect(self.open_macro_dialog)
        self.dock.flow_toggle_requested.connect(self.toggle_flow_watcher)
        self.dock.settings_requested.connect(self.open_recorder_settings)
        self.dock.export_xml_requested.connect(self.export_xml_snapshot)
        self.dock.draw_container_requested.connect(self.toggle_drawing_container)
        self.dock.auto_keyboard_requested.connect(self.auto_detect_keyboard)
        self.dock.pin_toggled.connect(self._on_pin_toggled)
        self.dock.filter_changed.connect(self._on_filter_changed)
        self.dock.quit_requested.connect(self.quit_application)

    def _on_pin_toggled(self, pinned: bool) -> None:
        if pinned and self.mock_window is None and not self._target_hwnd:
            wins = find_target_windows("Phone-", serial=self.serial)
            if wins:
                self._target_hwnd, _title = wins[0]
            else:
                self.is_pinned = False
                self.dock.set_pinned_state(False)
                self.dock.set_status_text("⚠️ Chưa thấy cửa sổ điện thoại để ghim!")
                return

        self.is_pinned = pinned
        if pinned:
            logger.info("🔒 Đã ghim cứng cửa sổ hwnd=%s (serial=%s)", self._target_hwnd, self.serial)
            self.dock.set_status_text(f"🔒 Đã ghim cứng: Phone-{self.serial or '?'}")
        else:
            logger.info("🔓 Đã bỏ ghim cửa sổ.")
            self.dock.set_status_text("🔓 Đã bỏ ghim cửa sổ")

    def _init_device_connection(self) -> None:
        if self.demo:
            logger.info("Chế độ Demo: bỏ qua kết nối ADB thực tế.")
            self.dock.set_device_name("Phone-DEMO_DEVICE")
            self.dock.set_status_text("Chế độ Demo (không cần điện thoại)")
            return

        logger.info("Đường dẫn ADB: %s", self.adb_path)
        serials = list_connected_serials(self.adb_path)
        logger.info("Thiết bị ADB đang kết nối: %s", serials or "Không có")
        if serials:
            self.serial = serials[0]
            self.dock.set_device_name(f"Phone-{self.serial}")
            if u2 is not None:
                try:
                    logger.info("Đang kết nối uiautomator2 tới %s...", self.serial)
                    self.device_client = u2.connect(self.serial)
                    logger.info("Đã kết nối uiautomator2 tới %s.", self.serial)
                    self.dock.set_status_text("Đã kết nối uiautomator2")
                    return
                except Exception as exc:
                    logger.warning("uiautomator2 không khả dụng (%s), dùng fallback adb exec-out.", exc)
            self.dock.set_status_text("Đã kết nối ADB (exec-out)")
        else:
            self.dock.set_device_name("")
            self.dock.set_status_text("Chưa thấy thiết bị ADB")

    def _track_target_window(self) -> None:
        if self.mock_window is not None:
            if not self.mock_window.isVisible() or self.mock_window.isMinimized():
                self.hide()
                return
            pos = self.mock_window.mapToGlobal(QPoint(0, 0))
            geo = WindowGeometry(
                hwnd=int(self.mock_window.winId()),
                title=self.mock_window.windowTitle(),
                x=pos.x(),
                y=pos.y(),
                width=self.mock_window.width(),
                height=self.mock_window.height(),
                visible=True,
                minimized=False,
            )
        else:
            if not self._target_hwnd and not self.is_pinned:
                wins = find_target_windows("Phone-", serial=self.serial)
                if wins:
                    self._target_hwnd, title = wins[0]
                    logger.info("Đã bám cửa sổ mục tiêu: '%s' (hwnd=%s)", title, self._target_hwnd)
                    if title.startswith("Phone-"):
                        parsed_serial = title.split("Phone-", 1)[1].split(" ", 1)[0].strip()
                        if parsed_serial and parsed_serial != self.serial:
                            self.serial = parsed_serial
                            self.dock.set_device_name(f"Phone-{self.serial}")
            geo = get_window_geometry(self._target_hwnd, qt_dpr=self.devicePixelRatioF()) if self._target_hwnd else None
            if geo is None:
                if not self.is_pinned:
                    if self._target_hwnd:
                        logger.info("Mất cửa sổ mục tiêu, đang chờ QtScrcpy...")
                    self._target_hwnd = 0
                self.hide()
                return

        if not geo.visible or geo.minimized or geo.width <= 0 or geo.height <= 0:
            self.hide()
            return

        new_geo = (geo.x, geo.y, geo.width, geo.height)
        if new_geo != self._last_geo:
            self._last_geo = new_geo
            self.setGeometry(*new_geo)
        self.dock.sync_position(geo.x, geo.y, geo.width, geo.height)

        if self.is_scanning and not self.isVisible():
            self.show()
            self.raise_()

    def _toggle_ibeam(self) -> None:
        if self.isVisible() and self.is_scanning:
            self.ibeam_visible = not self.ibeam_visible
            self.update()

    # ------------------------------------------------------------------
    # XML Scanning & Filtering
    # ------------------------------------------------------------------
    def start_xml_scan(self) -> None:
        self.is_scanning = True
        self.dock.set_scan_state(True)
        self.dock.set_status_text("Đang quét XML...")
        self.show()
        self.raise_()
        self.setFocus()

        worker = XMLScannerWorker(
            serial=self.serial,
            device_client=self.device_client,
            adb_path=self.adb_path,
            demo=self.demo,
        )
        worker.scan_success.connect(self._on_scan_success)
        worker.scan_failed.connect(self._on_scan_failed)
        worker.finished.connect(lambda: self._cleanup_worker(worker))
        self._workers.append(worker)
        worker.start()

    def _on_scan_success(self, nodes: list[UiNode], pw: int, ph: int, raw_xml: str) -> None:
        self.phone_w = pw
        self.phone_h = ph
        self.last_raw_xml = raw_xml
        custom_nodes = [c.to_ui_node() for c in self.custom_containers]
        self.nodes = nodes + custom_nodes
        self._apply_filter()
        self.dock.set_status_text(f"Quét xong ({len(self.visible_nodes)} phần tử)")
        self.update()

    def _on_scan_failed(self, msg: str) -> None:
        self.dock.set_status_text(msg)

    def _on_filter_changed(self, mode: FilterMode) -> None:
        try:
            self.filter_mode = mode
            self._apply_filter()
            self.update()
            logger.info("Bộ lọc hiển thị -> %s (%d/%d)", mode.value, len(self.visible_nodes), len(self.nodes))
        except Exception as exc:
            logger.exception("Lỗi khi đổi bộ lọc %s: %s", mode, exc)
            self.dock.set_status_text(f"Lỗi bộ lọc: {exc}")

    def _apply_filter(self) -> None:
        self.visible_nodes = filter_nodes(self.nodes, self.filter_mode, self.phone_w, self.phone_h)
        self.dock.set_element_counts(len(self.visible_nodes), len(self.nodes))

    def exit_scan_mode(self) -> None:
        self.is_scanning = False
        self.is_copy_text_mode = False
        self.is_drawing_container = False
        self.dock.set_copy_text_state(False)
        self.dock.set_drawing_state(False)
        self.dock.set_scan_state(False)
        self.dock.set_status_text("Đã tắt Overlay")
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.hide()

    def toggle_copy_text_mode(self) -> None:
        """Toggle click-to-copy text mode (auto-scans XML if not scanning yet)."""
        if not self.is_scanning:
            self.start_xml_scan()
        if self.is_drawing_container:
            self.is_drawing_container = False
            self.dock.set_drawing_state(False)
        self.is_copy_text_mode = not self.is_copy_text_mode
        self.dock.set_copy_text_state(self.is_copy_text_mode)
        if self.is_copy_text_mode:
            self.setCursor(Qt.CursorShape.IBeamCursor)
            self.dock.set_status_text("📋 [COPY TEXT] Click vào khung bất kỳ để copy chữ (ESC để thoát)")
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)
            self.dock.set_status_text("Đã tắt chế độ Copy Text")

    def _copy_node_text(self, node: UiNode) -> bool:
        val = node.text or node.content_desc or node.label
        if not val:
            return False
        QApplication.clipboard().setText(val)
        preview = val if len(val) <= 32 else val[:29] + "..."
        logger.info("📋 Copy Text -> \"%s\"", preview)
        self.dock.set_status_text(f"📋 Đã copy: \"{preview}\"")
        return True

    # ------------------------------------------------------------------
    # Custom Container Drawing (F9) & Grid (Ctrl+K)
    # ------------------------------------------------------------------
    def toggle_drawing_container(self) -> None:
        if not self.is_scanning:
            self.is_scanning = True
            self.dock.set_scan_state(True)
            self.show()
            self.raise_()
        self.is_drawing_container = not self.is_drawing_container
        self.dock.set_drawing_state(self.is_drawing_container)
        self.setCursor(Qt.CursorShape.CrossCursor if self.is_drawing_container else Qt.CursorShape.ArrowCursor)
        self.draw_start = None
        self.draw_current = None
        self.update()

    def auto_detect_keyboard(self) -> None:
        if not self.is_scanning:
            self.start_xml_scan()
        candidates = detect_keyboard_candidates(self.nodes, self.phone_w, self.phone_h)
        if candidates:
            target = candidates[0]
            self.dock.set_status_text(f"🎯 Chọn vùng bàn phím: {target.label}")
            self._open_grid_picker_for_node(target)
        else:
            self.dock.set_status_text("Không tìm thấy vùng bàn phím; hãy kéo chuột để vẽ khung.")
            self.toggle_drawing_container()

    def _open_grid_picker_for_node(self, node: UiNode) -> None:
        popup = WordTablePickerPopup(self)
        popup.grid_selected.connect(lambda r, c, n=node: self._apply_grid_to_node(n, r, c))
        ox, oy = device_to_overlay(
            node.bounds.center_x, node.bounds.y1, self.phone_w, self.phone_h, self.width(), self.height()
        )
        popup.move(self.mapToGlobal(QPoint(ox, max(10, oy - 120))))
        popup.show()

    def _apply_grid_to_node(self, node: UiNode, rows: int, cols: int) -> None:
        kmap = default_4x3_key_map() if (rows == 4 and cols == 3) else {}
        grid = GridConfig(rows=rows, cols=cols, key_map=kmap)
        node.grid = grid
        for container in self.custom_containers:
            if f"custom:{container.name}" == node.node_id:
                container.grid = grid
        self.dock.set_status_text(f"📐 Đã chia lưới {rows}×{cols} cho {node.label}")
        self.update()

    # ------------------------------------------------------------------
    # Mouse & Keyboard Interaction
    # ------------------------------------------------------------------
    def _nodes_at_overlay_pos(self, pos: QPoint) -> list[UiNode]:
        dx, dy = overlay_to_device(pos.x(), pos.y(), self.phone_w, self.phone_h, self.width(), self.height())
        hits = [n for n in self.visible_nodes if n.bounds.contains(dx, dy)]
        hits.sort(key=lambda n: (not n.is_custom, n.bounds.area))
        return hits

    def mousePressEvent(self, event: QMouseEvent) -> None:
        pos = event.position().toPoint()
        if self.is_drawing_container and event.button() == Qt.MouseButton.LeftButton:
            self.draw_start = pos
            self.draw_current = pos
            self.update()
            return

        if event.button() == Qt.MouseButton.RightButton:
            hits = self._nodes_at_overlay_pos(pos)
            if hits:
                self._show_context_menu(event.globalPosition().toPoint(), hits)
            return

        if event.button() == Qt.MouseButton.LeftButton:
            if self.is_copy_text_mode:
                hits = self._nodes_at_overlay_pos(pos)
                picked = next((n for n in hits if n.text or n.content_desc), hits[0] if hits else None)
                if picked and self._copy_node_text(picked):
                    return
                self.dock.set_status_text("⚠️ Khung này không có text để copy")
                return
            dx, dy = overlay_to_device(pos.x(), pos.y(), self.phone_w, self.phone_h, self.width(), self.height())
            self._dispatch_tap(dx, dy)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        pos = event.position().toPoint()
        if self.is_drawing_container and self.draw_start is not None:
            self.draw_current = pos
            self.update()
            return
        hits = self._nodes_at_overlay_pos(pos)
        new_hover = hits[0] if hits else None
        if new_hover is not self.hovered_node:
            self.hovered_node = new_hover
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self.is_drawing_container and self.draw_start is not None and event.button() == Qt.MouseButton.LeftButton:
            p1, p2 = self.draw_start, event.position().toPoint()
            self.is_drawing_container = False
            self.dock.set_drawing_state(False)
            self.setCursor(Qt.CursorShape.ArrowCursor)
            self.draw_start = None
            self.draw_current = None

            ox1, ox2 = min(p1.x(), p2.x()), max(p1.x(), p2.x())
            oy1, oy2 = min(p1.y(), p2.y()), max(p1.y(), p2.y())
            if (ox2 - ox1) >= 20 and (oy2 - oy1) >= 20:
                dx1, dy1 = overlay_to_device(ox1, oy1, self.phone_w, self.phone_h, self.width(), self.height())
                dx2, dy2 = overlay_to_device(ox2, oy2, self.phone_w, self.phone_h, self.width(), self.height())
                self.container_counter += 1
                name = f"#Container{self.container_counter:02d}"
                container = CustomContainer(name=name, bounds=Bounds(dx1, dy1, dx2, dy2))
                self.custom_containers.append(container)
                node = container.to_ui_node()
                self.nodes.append(node)
                self._apply_filter()
                self.update()
                self._open_grid_picker_for_node(node)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        key = event.key()
        mods = event.modifiers()

        if key == Qt.Key.Key_Escape:
            if self.is_copy_text_mode:
                self.toggle_copy_text_mode()
            elif self.is_drawing_container:
                self.toggle_drawing_container()
            else:
                self.exit_scan_mode()
            return
        if (mods & Qt.KeyboardModifier.ControlModifier) and key == Qt.Key.Key_C:
            if self.hovered_node is not None:
                self._copy_node_text(self.hovered_node)
            return
        if key == Qt.Key.Key_F5:
            self.start_xml_scan()
            return
        if key == Qt.Key.Key_F9:
            self.toggle_drawing_container()
            return
        if key == Qt.Key.Key_F8:
            self._play_active_macro()
            return
        if (mods & Qt.KeyboardModifier.ControlModifier) and key == Qt.Key.Key_K:
            self.auto_detect_keyboard()
            return

        # Hardware 0-9 / Backspace / Enter forwarding
        text = event.text()
        if text and text in "0123456789":
            self._handle_digit_key(text)
        elif key == Qt.Key.Key_Backspace:
            self._handle_special_key("Backspace", 67)
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._handle_special_key("Enter", 66)

    def _handle_digit_key(self, digit: str) -> None:
        for node in reversed(self.visible_nodes):
            if node.grid and digit in node.grid.key_map:
                r, c = node.grid.key_map[digit]
                for rr, cc, cell_b in compute_grid_cells(node.bounds, node.grid.rows, node.grid.cols):
                    if (rr, cc) == (r, c):
                        self._dispatch_tap(cell_b.center_x, cell_b.center_y)
                        return
        for node in self.visible_nodes:
            if node.text == digit or node.content_desc == digit:
                self._dispatch_tap(node.bounds.center_x, node.bounds.center_y)
                return
        self._dispatch_keyevent(f"KEYCODE_{digit}")

    def _handle_special_key(self, name: str, keycode: int) -> None:
        for node in reversed(self.visible_nodes):
            if node.grid and name in node.grid.key_map:
                r, c = node.grid.key_map[name]
                for rr, cc, cell_b in compute_grid_cells(node.bounds, node.grid.rows, node.grid.cols):
                    if (rr, cc) == (r, c):
                        self._dispatch_tap(cell_b.center_x, cell_b.center_y)
                        return
        self._dispatch_keyevent(keycode)

    def _dispatch_tap(self, dx: int, dy: int) -> None:
        logger.info("👆 Tap (%d, %d)", dx, dy)
        if self.macro_dialog and self.macro_dialog.is_recording:
            self.macro_dialog.append_recorded_step("tap", x=dx, y=dy)
        if self.flow_thread:
            self.flow_thread.notify_interaction()

        worker = TapWorker(dx, dy, self.serial, self.device_client, self.adb_path, demo=self.demo)
        worker.finished_msg.connect(self.dock.set_status_text)
        worker.finished.connect(lambda: self._cleanup_worker(worker))
        self._workers.append(worker)
        worker.start()

    def _dispatch_keyevent(self, keycode: int | str) -> None:
        if self.macro_dialog and self.macro_dialog.is_recording:
            self.macro_dialog.append_recorded_step("key", key=str(keycode))
        if self.flow_thread:
            self.flow_thread.notify_interaction()

        worker = KeyWorker(keycode, self.serial, self.device_client, self.adb_path, demo=self.demo)
        worker.finished_msg.connect(self.dock.set_status_text)
        worker.finished.connect(lambda: self._cleanup_worker(worker))
        self._workers.append(worker)
        worker.start()

    # ------------------------------------------------------------------
    # Context Menu & Selector Helper
    # ------------------------------------------------------------------
    def _show_context_menu(self, global_pos: QPoint, hits: list[UiNode]) -> None:
        target = hits[0]
        menu = QMenu(self)

        # Quick Copy Text at very top of context menu
        best_text_node = next((n for n in hits if n.text or n.content_desc), target)
        if best_text_node.text:
            preview = best_text_node.text[:35] + ("..." if len(best_text_node.text) > 35 else "")
            act_copy_txt = QAction(f"📋 Copy Text: \"{preview}\"", menu)
            act_copy_txt.triggered.connect(lambda: self._copy_text(best_text_node.text, "Text"))
            menu.addAction(act_copy_txt)
        if best_text_node.content_desc and best_text_node.content_desc != best_text_node.text:
            preview_d = best_text_node.content_desc[:35] + ("..." if len(best_text_node.content_desc) > 35 else "")
            act_copy_desc = QAction(f"📋 Copy Desc: \"{preview_d}\"", menu)
            act_copy_desc.triggered.connect(lambda: self._copy_text(best_text_node.content_desc, "Desc"))
            menu.addAction(act_copy_desc)
        if best_text_node.text or best_text_node.content_desc:
            menu.addSeparator()

        act_grid = QAction("📐 Chia lưới bàn phím ảo (Word-Style)...", menu)
        act_grid.triggered.connect(lambda: self._open_grid_picker_for_node(target))
        menu.addAction(act_grid)

        if len(hits) > 1:
            sub = menu.addMenu(f"🎯 Chọn khung khác tại vị trí này ({len(hits)} khung)")
            for n in hits:
                act = QAction(f"{n.label} [{n.bounds.width}×{n.bounds.height}]", sub)
                act.triggered.connect(lambda _=False, node=n: self._open_grid_picker_for_node(node))
                sub.addAction(act)

        menu.addSeparator()
        u2_sel = generate_u2_selector(target)
        xpath_sel = generate_xpath(target)
        coords_sel = f"d.click({target.bounds.center_x}, {target.bounds.center_y})"

        act_u2 = QAction(f"📋 Copy uiautomator2: {u2_sel[:38]}", menu)
        act_u2.triggered.connect(lambda: self._copy_text(u2_sel, "uiautomator2 selector"))

        act_xp = QAction(f"📋 Copy XPath: {xpath_sel[:38]}", menu)
        act_xp.triggered.connect(lambda: self._copy_text(xpath_sel, "XPath"))

        act_xy = QAction(f"📍 Copy Tọa độ: {coords_sel}", menu)
        act_xy.triggered.connect(lambda: self._copy_text(coords_sel, "Tọa độ click"))

        act_info = QAction("ℹ️ Xem đầy đủ thuộc tính", menu)
        act_info.triggered.connect(lambda: self._show_attributes_dialog(target))

        menu.addActions([act_u2, act_xp, act_xy, act_info])

        if target.is_custom:
            menu.addSeparator()
            act_del = QAction(f"🗑 Xóa {target.short_id}", menu)
            act_del.triggered.connect(lambda: self._remove_custom_container(target))
            menu.addAction(act_del)

        menu.exec(global_pos)

    def _copy_text(self, text: str, label: str) -> None:
        QApplication.clipboard().setText(text)
        self.dock.set_status_text(f"📋 Đã copy {label}")

    def _show_attributes_dialog(self, node: UiNode) -> None:
        dlg = QDialog(self)
        dlg.setWindowTitle(f"Thuộc tính: {node.label}")
        dlg.resize(440, 320)
        layout = QVBoxLayout(dlg)
        txt = QPlainTextEdit()
        txt.setReadOnly(True)
        lines = [f"{k}: {v}" for k, v in node.to_dict().items()]
        lines.append(f"xpath: {generate_xpath(node)}")
        lines.append(f"u2: {generate_u2_selector(node)}")
        txt.setPlainText("\n".join(lines))
        layout.addWidget(txt)
        dlg.exec()

    def _remove_custom_container(self, node: UiNode) -> None:
        self.custom_containers = [c for c in self.custom_containers if f"custom:{c.name}" != node.node_id]
        self.nodes = [n for n in self.nodes if n is not node]
        self._apply_filter()
        self.update()

    # ------------------------------------------------------------------
    # Painting
    # ------------------------------------------------------------------
    def paintEvent(self, _event) -> None:
        if not self.is_scanning:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        ow, oh = self.width(), self.height()

        for node in self.visible_nodes:
            x1, y1 = device_to_overlay(node.bounds.x1, node.bounds.y1, self.phone_w, self.phone_h, ow, oh)
            x2, y2 = device_to_overlay(node.bounds.x2, node.bounds.y2, self.phone_w, self.phone_h, ow, oh)
            rect = QRect(x1, y1, max(2, x2 - x1), max(2, y2 - y1))

            if node.is_custom:
                color = QColor("#f59e0b")
                pen = QPen(color, 2, Qt.PenStyle.DashLine)
            elif node.is_input:
                color = QColor("#c084fc")
                pen = QPen(color, 2)
            else:
                color = QColor("#00e5ff")
                pen = QPen(color, 1.5)

            if node is self.hovered_node:
                painter.setBrush(QBrush(QColor(color.red(), color.green(), color.blue(), 45)))
            else:
                painter.setBrush(Qt.BrushStyle.NoBrush)

            painter.setPen(pen)
            painter.drawRect(rect)

            if node.is_input and self.ibeam_visible:
                cx = rect.x() + 10
                painter.setPen(QPen(QColor("#e879f9"), 2))
                painter.drawLine(cx, rect.y() + 6, cx, rect.bottom() - 6)

            if node.grid:
                painter.setPen(QPen(QColor(0, 229, 255, 160), 1, Qt.PenStyle.DotLine))
                for _r, _c, cell_b in compute_grid_cells(node.bounds, node.grid.rows, node.grid.cols):
                    gx1, gy1 = device_to_overlay(cell_b.x1, cell_b.y1, self.phone_w, self.phone_h, ow, oh)
                    gx2, gy2 = device_to_overlay(cell_b.x2, cell_b.y2, self.phone_w, self.phone_h, ow, oh)
                    painter.drawRect(QRect(gx1, gy1, gx2 - gx1, gy2 - gy1))

            if node.label:
                painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
                painter.setPen(color)
                painter.drawText(rect.x() + 2, max(12, rect.y() - 3), node.label[:26])

        if self.is_drawing_container and self.draw_start and self.draw_current:
            rx1 = min(self.draw_start.x(), self.draw_current.x())
            ry1 = min(self.draw_start.y(), self.draw_current.y())
            rw = abs(self.draw_current.x() - self.draw_start.x())
            rh = abs(self.draw_current.y() - self.draw_start.y())
            painter.setPen(QPen(QColor("#fbbf24"), 2, Qt.PenStyle.DashLine))
            painter.setBrush(QBrush(QColor(251, 191, 36, 40)))
            painter.drawRect(rx1, ry1, rw, rh)
            painter.setPen(QColor("#fde68a"))
            painter.drawText(rx1 + 4, max(14, ry1 - 4), f"✏️ #Container{self.container_counter + 1:02d} [{rw}×{rh} px]")

    # ------------------------------------------------------------------
    # Auxiliary Dialogs & Export
    # ------------------------------------------------------------------
    def open_adb_terminal(self) -> None:
        if self.adb_dialog is None:
            self.adb_dialog = AdbCommandDialog(self.serial, self.adb_path, self)
        else:
            self.adb_dialog.set_target(self.serial, self.adb_path)
        self.adb_dialog.show()
        self.adb_dialog.raise_()

    def open_macro_dialog(self) -> None:
        if self.macro_dialog is None:
            self.macro_dialog = MacroManagerDialog(self.data_dir, self.serial, self)
            self.macro_dialog.play_requested.connect(self._start_macro_playback)
        self.macro_dialog.show()
        self.macro_dialog.raise_()

    def _play_active_macro(self) -> None:
        if self.macro_dialog is None:
            self.macro_dialog = MacroManagerDialog(self.data_dir, self.serial, self)
            self.macro_dialog.play_requested.connect(self._start_macro_playback)
        prof = self.macro_dialog.get_active_profile()
        if prof:
            self._start_macro_playback(prof)

    def _start_macro_playback(self, profile: MacroProfile) -> None:
        self.macro_worker = MacroPlaybackWorker(
            profile, self.serial, self.device_client, self.adb_path, demo=self.demo
        )
        self.macro_worker.playback_finished.connect(self.dock.set_status_text)
        self.macro_worker.start()

    def open_recorder_settings(self) -> None:
        dlg = XmlRecorderSettingsDialog(self.data_dir, self.recorder_settings, self)
        if dlg.exec():
            self.recorder_settings = dlg.settings
            self.dock.set_status_text("Đã lưu cài đặt Flow Recorder")

    def toggle_flow_watcher(self) -> None:
        if self.flow_thread is not None and self.flow_thread.isRunning():
            self.flow_thread.stop()
            self.dock.set_flow_state(False)
            return
        self.flow_thread = XmlFlowWatcherThread(
            self.recorder_settings, self.serial, self.device_client, self.adb_path, demo=self.demo
        )
        self.flow_thread.snapshot_captured.connect(lambda c, _act: self.dock.set_flow_state(True, c))
        self.flow_thread.watcher_stopped.connect(
            lambda _dir, count: (
                self.dock.set_flow_state(False),
                self.dock.set_status_text(f"Flow dừng ({count} màn)"),
            )
        )
        self.dock.set_flow_state(True, 0)
        self.flow_thread.start()

    def export_xml_snapshot(self) -> None:
        try:
            xml_text = self.last_raw_xml
            if not xml_text:
                xml_text = DEMO_XML if self.demo else dump_xml_in_memory(self.serial, self.device_client, self.adb_path)
            out_dir = get_default_xml_export_dir()
            out_dir.mkdir(parents=True, exist_ok=True)
            main_file = out_dir / "window_dump.xml"
            ts_file = out_dir / f"window_dump_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xml"
            main_file.write_text(xml_text, encoding="utf-8")
            ts_file.write_text(xml_text, encoding="utf-8")
            self.dock.set_status_text(f"📥 Đã xuất XML: {main_file.name}")
            if hasattr(os, "startfile"):
                os.startfile(str(out_dir))
        except Exception as exc:
            QMessageBox.warning(self, "Lỗi xuất XML", str(exc))

    def _cleanup_worker(self, worker: Any) -> None:
        if hasattr(worker, "isRunning") and worker.isRunning():
            worker.wait(200)
        if hasattr(worker, "deleteLater"):
            worker.deleteLater()
        if worker in self._workers:
            self._workers.remove(worker)

    def quit_application(self) -> None:
        logger.removeHandler(self._log_handler)
        if self.flow_thread and self.flow_thread.isRunning():
            self.flow_thread.stop()
            self.flow_thread.wait(1500)
        self.track_timer.stop()
        self.blink_timer.stop()
        QApplication.quit()
