"""Centralized file, console, Qt, and crash logging setup."""

from __future__ import annotations

import faulthandler
import logging
import sys
import threading
import traceback
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QtMsgType, qInstallMessageHandler

LOGGER_NAME = "scrcpy_overlay"
_CRASH_FILE_HANDLE = None


def setup_logging(data_dir: Optional[Path] = None) -> tuple[logging.Logger, Optional[Path]]:
    """
    Configure console + file logging, faulthandler, sys.excepthook,
    threading.excepthook, and Qt message handler.
    """
    global _CRASH_FILE_HANDLE

    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(logging.INFO)
    logger.propagate = False

    # Clear existing handlers on re-init
    for h in list(logger.handlers):
        logger.removeHandler(h)

    fmt = logging.Formatter("[%(asctime)s] [%(levelname)s] %(message)s", datefmt="%H:%M:%S")

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(fmt)
    logger.addHandler(stream_handler)

    log_path: Optional[Path] = None
    if data_dir is not None:
        data_dir.mkdir(parents=True, exist_ok=True)
        log_path = data_dir / "app.log"
        file_handler = logging.FileHandler(log_path, mode="a", encoding="utf-8")
        file_handler.setFormatter(
            logging.Formatter("[%(asctime)s] [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
        )
        logger.addHandler(file_handler)

        crash_path = data_dir / "crash.log"
        try:
            _CRASH_FILE_HANDLE = open(crash_path, "a", encoding="utf-8")
            faulthandler.enable(file=_CRASH_FILE_HANDLE, all_threads=True)
        except Exception:
            faulthandler.enable(all_threads=True)
    else:
        faulthandler.enable(all_threads=True)

    def _sys_excepthook(exc_type, exc_value, exc_tb) -> None:
        msg = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        logger.error("UNHANDLED EXCEPTION:\n%s", msg)

    def _thread_excepthook(args: threading.ExceptHookArgs) -> None:
        msg = "".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback))
        logger.error("THREAD EXCEPTION (%s):\n%s", args.thread.name if args.thread else "?", msg)

    def _qt_msg_handler(mode: QtMsgType, _context, message: str) -> None:
        if mode in (QtMsgType.QtCriticalMsg, QtMsgType.QtFatalMsg):
            logger.error("[Qt] %s", message)
        elif mode == QtMsgType.QtWarningMsg:
            logger.warning("[Qt] %s", message)

    sys.excepthook = _sys_excepthook
    threading.excepthook = _thread_excepthook
    qInstallMessageHandler(_qt_msg_handler)

    return logger, log_path
