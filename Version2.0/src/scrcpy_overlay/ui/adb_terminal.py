"""Device-isolated quick ADB command terminal dialog."""

from __future__ import annotations

import subprocess
import sys
from typing import Optional

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont, QKeyEvent
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..core.adb import normalize_adb_command


class CommandLineEdit(QLineEdit):
    """LineEdit with Up/Down command history navigation."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.history: list[str] = []
        self.history_idx: int = -1

    def push_history(self, cmd: str) -> None:
        if cmd and (not self.history or self.history[-1] != cmd):
            self.history.append(cmd)
        self.history_idx = len(self.history)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Up and self.history:
            self.history_idx = max(0, self.history_idx - 1)
            self.setText(self.history[self.history_idx])
            return
        if event.key() == Qt.Key.Key_Down and self.history:
            self.history_idx = min(len(self.history), self.history_idx + 1)
            if self.history_idx < len(self.history):
                self.setText(self.history[self.history_idx])
            else:
                self.clear()
            return
        super().keyPressEvent(event)


class AdbCommandWorker(QThread):
    """Run a normalized ADB command in the background."""

    output_ready = Signal(str)

    def __init__(self, cmd_args: list[str]) -> None:
        super().__init__()
        self.cmd_args = cmd_args

    def run(self) -> None:
        flags = subprocess.CREATE_NO_WINDOW if sys.platform.startswith("win") else 0
        try:
            res = subprocess.run(
                self.cmd_args,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=15,
                creationflags=flags,
            )
            out = (res.stdout or "").strip()
            err = (res.stderr or "").strip()
            combined = "\n".join(part for part in (out, err) if part)
            self.output_ready.emit(combined or f"(exit code {res.returncode})")
        except subprocess.TimeoutExpired:
            self.output_ready.emit("[TIMEOUT] Lệnh vượt quá 15 giây.")
        except Exception as exc:
            self.output_ready.emit(f"[ERROR] {exc}")


class AdbCommandDialog(QDialog):
    """Matrix-styled quick ADB terminal strictly bound to active device serial."""

    def __init__(
        self,
        serial: Optional[str],
        adb_path: str = "adb",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.serial = serial
        self.adb_path = adb_path
        self._workers: list[AdbCommandWorker] = []

        self.setWindowTitle(f"💻 ADB Terminal — Target: {serial or 'No Device'}")
        self.resize(680, 440)
        self.setStyleSheet(
            """
            QDialog { background-color: #050a08; color: #00ff88; }
            QLabel { color: #00ff88; font-family: Consolas; font-weight: bold; }
            QPlainTextEdit {
                background-color: #020504; color: #22c55e;
                border: 1px solid #14532d; font-family: Consolas; font-size: 12px;
            }
            QLineEdit {
                background-color: #09140e; color: #4ade80;
                border: 1px solid #22c55e; padding: 6px; font-family: Consolas; font-size: 12px;
            }
            QPushButton {
                background-color: #0a2015; color: #4ade80;
                border: 1px solid #22c55e; border-radius: 4px; padding: 4px 10px;
                font-family: Consolas; font-size: 11px; font-weight: bold;
            }
            QPushButton:hover { background-color: #166534; color: #ffffff; }
            """
        )

        layout = QVBoxLayout(self)
        self.lbl_target = QLabel(f"🔒 Target Device Isolation: -s {serial or '<none>'}")
        layout.addWidget(self.lbl_target)

        quick_row = QHBoxLayout()
        for label, cmd in [
            ("🏠 Home", "shell input keyevent 3"),
            ("◀ Back", "shell input keyevent 4"),
            ("⏻ Power", "shell input keyevent 26"),
            ("☰ Menu", "shell input keyevent 187"),
            ("📐 Size", "shell wm size"),
            ("🌐 IP", "shell ip route"),
            ("🧹 Clear", "__clear__"),
        ]:
            btn = QPushButton(label)
            if cmd == "__clear__":
                btn.clicked.connect(lambda: self.output_box.clear())
            else:
                btn.clicked.connect(lambda _=False, c=cmd: self.run_command(c))
            quick_row.addWidget(btn)
        layout.addLayout(quick_row)

        self.output_box = QPlainTextEdit()
        self.output_box.setReadOnly(True)
        self.output_box.setFont(QFont("Consolas", 10))
        layout.addWidget(self.output_box)

        input_row = QHBoxLayout()
        self.input_edit = CommandLineEdit()
        self.input_edit.setPlaceholderText("Nhập lệnh ADB (VD: shell getprop ro.product.model)...")
        self.input_edit.returnPressed.connect(self._on_submit)
        btn_run = QPushButton("▶ Chạy")
        btn_run.clicked.connect(self._on_submit)
        input_row.addWidget(self.input_edit, 1)
        input_row.addWidget(btn_run)
        layout.addLayout(input_row)

    def set_target(self, serial: Optional[str], adb_path: str) -> None:
        self.serial = serial
        self.adb_path = adb_path
        self.setWindowTitle(f"💻 ADB Terminal — Target: {serial or 'No Device'}")
        self.lbl_target.setText(f"🔒 Target Device Isolation: -s {serial or '<none>'}")

    def _on_submit(self) -> None:
        raw = self.input_edit.text().strip()
        if not raw:
            return
        self.input_edit.push_history(raw)
        self.input_edit.clear()
        self.run_command(raw)

    def run_command(self, raw_cmd: str) -> None:
        args = normalize_adb_command(raw_cmd, self.serial, self.adb_path)
        self.output_box.appendPlainText(f"$ {' '.join(args)}")
        worker = AdbCommandWorker(args)
        worker.output_ready.connect(self.output_box.appendPlainText)
        worker.finished.connect(lambda: self._cleanup_worker(worker))
        self._workers.append(worker)
        worker.start()

    def _cleanup_worker(self, worker: AdbCommandWorker) -> None:
        if worker in self._workers:
            self._workers.remove(worker)
