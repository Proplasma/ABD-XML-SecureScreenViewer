"""Canonical application entrypoint for ScrcpySecureOverlay v2.0.2."""

from __future__ import annotations

import argparse
import io
import sys

from PySide6.QtWidgets import QApplication

from .core.config import get_app_data_dir
from .core.logger import setup_logging
from .core.window_tracker import enable_per_monitor_dpi_awareness
from .ui.mock_window import MockQtScrcpyWindow
from .ui.overlay import TransparentOverlay


def _configure_utf8_stdio() -> None:
    if sys.platform.startswith("win"):
        if hasattr(sys.stdout, "reconfigure"):
            try:
                sys.stdout.reconfigure(encoding="utf-8", errors="replace")
                sys.stderr.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
        elif hasattr(sys.stdout, "buffer"):
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
            sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")


def main(argv: list[str] | None = None) -> int:
    _configure_utf8_stdio()

    parser = argparse.ArgumentParser(description="ScrcpySecureOverlay v2.0.2")
    parser.add_argument("--demo", action="store_true", help="Run with built-in Mock QtScrcpy window")
    parser.add_argument("--portable", action="store_true", help="Store config/macros in local folder")
    args = parser.parse_args(argv)

    data_dir = get_app_data_dir(portable=args.portable)
    log, log_path = setup_logging(data_dir)
    log.info("[1/5] Khởi động ScrcpySecureOverlay v2.0.2...")

    enable_per_monitor_dpi_awareness()
    log.info("[2/5] Đã kích hoạt Windows Per-Monitor DPI Awareness.")
    log.info("[3/5] Thư mục dữ liệu: %s (Log: %s)", data_dir, log_path)

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    mock_win = None
    if args.demo:
        log.info("[4/5] Mở cửa sổ Mock QtScrcpy (--demo)...")
        mock_win = MockQtScrcpyWindow()
        mock_win.show()
    else:
        log.info("[4/5] Khởi tạo Overlay & External Control Dock...")

    overlay = TransparentOverlay(data_dir=data_dir, demo=args.demo, mock_window=mock_win)
    if args.demo:
        overlay.start_xml_scan()

    log.info("[5/5] Hệ thống đã sẵn sàng! (Đang chạy Event Loop)")
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
