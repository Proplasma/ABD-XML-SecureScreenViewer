"""Detailed UI stress test for Dock layout, Log Drawer, Filters, Pin, and File Logging."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from scrcpy_overlay.core.logger import setup_logging
from scrcpy_overlay.ui.mock_window import MockQtScrcpyWindow
from scrcpy_overlay.ui.overlay import TransparentOverlay


def test_ui_dock_filters_log_drawer_and_file_logging(tmp_path: Path):
    app = QApplication.instance() or QApplication([])
    logger, log_path = setup_logging(tmp_path)
    assert log_path == tmp_path / "app.log"

    mock = MockQtScrcpyWindow()
    mock.show()
    ov = TransparentOverlay(data_dir=tmp_path, demo=True, mock_window=mock)
    ov.start_xml_scan()

    actions: list = []
    # Toggle log drawer open/close/open
    actions.append(lambda: QTest.mouseClick(ov.dock.btn_log_toggle, Qt.MouseButton.LeftButton))
    actions.append(lambda: QTest.mouseClick(ov.dock.btn_log_toggle, Qt.MouseButton.LeftButton))
    actions.append(lambda: QTest.mouseClick(ov.dock.btn_log_toggle, Qt.MouseButton.LeftButton))

    # Click all 5 filter checkboxes in left mode
    for chk, _mode in ov.dock._filter_checks:
        actions.append(lambda c=chk: QTest.mouseClick(c, Qt.MouseButton.LeftButton))

    # Switch to bottom_top mode and click all 5 filter checkboxes again
    actions.append(lambda: QTest.mouseClick(ov.dock.btn_dock_pos, Qt.MouseButton.LeftButton))
    for chk, _mode in ov.dock._filter_checks:
        actions.append(lambda c=chk: QTest.mouseClick(c, Qt.MouseButton.LeftButton))

    # Switch back to left mode, toggle pin & copy text
    actions.append(lambda: QTest.mouseClick(ov.dock.btn_dock_pos, Qt.MouseButton.LeftButton))
    actions.append(lambda: QTest.mouseClick(ov.dock.btn_pin, Qt.MouseButton.LeftButton))
    actions.append(lambda: QTest.mouseClick(ov.dock.btn_copy_text, Qt.MouseButton.LeftButton))

    def run_next(idx: int = 0) -> None:
        if idx >= len(actions):
            app.quit()
            return
        actions[idx]()
        QTimer.singleShot(25, lambda: run_next(idx + 1))

    QTimer.singleShot(250, lambda: run_next(0))
    app.exec()

    assert ov.dock._log_expanded is True
    assert ov.dock._dock_position == "left"
    assert ov.is_pinned is True
    assert ov.is_copy_text_mode is True

    drawer_text = ov.dock.log_drawer.toPlainText()
    assert "Bộ lọc hiển thị" in drawer_text

    for h in logger.handlers:
        h.flush()
    file_text = log_path.read_text(encoding="utf-8")
    assert "Bộ lọc hiển thị -> has_text" in file_text
    assert "Đã ghim cứng" in file_text

    ov.quit_application()
    mock.close()
